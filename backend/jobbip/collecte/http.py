"""Client HTTP poli : lit un site en respectant son robots.txt, une pause et ses refus."""

import logging
import time
from collections.abc import Callable
from typing import NoReturn

import httpx
from protego import Protego

NOM = "JobBipIA"  # nom cherché dans robots.txt
AGENT = f"{NOM}/0.1"
DELAI = 3.0  # secondes entre deux requêtes au même site
DELAI_MAX = 60.0  # un site qui demande plus n'est pas collecté
REESSAIS = 3
ATTENTE_REESSAI = 2.0  # secondes, doublées à chaque réessai
REDIRECTIONS = 3
TAILLE_MAX = 5_000_000  # octets
REFUS = {401, 403, 429}

journal = logging.getLogger(__name__)


class AccesRefuse(Exception):
    """Le site refuse ou demande de ralentir : on s'arrête, on ne contourne pas."""


class SourceIndisponible(Exception):
    """Le site ne répond pas, même après les réessais."""


class PageIndisponible(Exception):
    """Cette page ne peut pas être lue ; le reste du site, peut-être."""

    def __init__(self, message: str, statut: int | None = None) -> None:
        super().__init__(message)
        self.statut = statut


def _attente(essai: int) -> float:
    return ATTENTE_REESSAI * float(2 ** (essai - 1))


class ClientPoli:
    """Un client par site. Après un refus du site, il n'envoie plus aucune requête."""

    def __init__(
        self,
        racine: str,
        *,
        delai: float = DELAI,
        transport: httpx.BaseTransport | None = None,
        horloge: Callable[[], float] = time.monotonic,
        dormir: Callable[[float], None] = time.sleep,
    ) -> None:
        self._racine = httpx.URL(racine)
        self._delai = delai
        self._horloge = horloge
        self._dormir = dormir
        self._derniere: float | None = None
        self._robots: Protego | None = None
        self._refus: str | None = None
        self._http = httpx.Client(
            transport=transport,
            timeout=httpx.Timeout(15, connect=5),
            headers={"User-Agent": AGENT},
            follow_redirects=False,  # chaque étape est contrôlée dans _lire
        )

    def page(self, url: str) -> str:
        """Le HTML de la page, si le site permet de la lire."""
        if self._refus:
            raise AccesRefuse(self._refus)
        try:
            adresse = httpx.URL(url)
        except httpx.InvalidURL as erreur:
            raise PageIndisponible(f"adresse invalide : {erreur}") from erreur
        self._verifier_site(adresse)
        if self._robots is None:
            robots = self._lire_robots()
            self._adopter_delai(robots)
            self._robots = robots
        return self._lire(adresse, self._robots)

    def _lire_robots(self) -> Protego:
        try:
            return Protego.parse(self._lire(self._racine.join("/robots.txt"), robots=None))
        except PageIndisponible as erreur:
            if erreur.statut is not None:  # 404 : le site n'a pas de règles
                return Protego.parse("")
            raise SourceIndisponible(f"robots.txt illisible : {erreur}") from erreur

    def _adopter_delai(self, robots: Protego) -> None:
        """Suit le rythme demandé par le site s'il est plus lent que le nôtre."""
        rythme = robots.request_rate(NOM)
        demande = max(
            robots.crawl_delay(NOM) or 0, rythme.seconds / rythme.requests if rythme and rythme.requests else 0
        )
        if demande > DELAI_MAX:
            self._refuser(f"robots.txt demande {demande:g} s entre deux requêtes")
        self._delai = max(self._delai, demande)

    def _refuser(self, raison: str) -> NoReturn:
        self._refus = raison
        journal.warning("acces_refuse site=%s raison=%r : arrêt de la source", self._racine.host, raison)
        raise AccesRefuse(raison)

    def _lire(self, adresse: httpx.URL, robots: Protego | None) -> str:
        for _ in range(REDIRECTIONS + 1):
            self._verifier_site(adresse)
            if robots and not robots.can_fetch(str(adresse), NOM):
                raise PageIndisponible(f"interdite par robots.txt : {adresse}")
            contenu = self._demander(adresse)
            if isinstance(contenu, str):
                return contenu
            adresse = contenu
        raise PageIndisponible(f"trop de redirections : {adresse}")

    def _verifier_site(self, adresse: httpx.URL) -> None:
        if (adresse.scheme, adresse.host, adresse.port) != ("https", self._racine.host, self._racine.port):
            raise PageIndisponible(f"hors du site {self._racine.host} : {adresse}")

    def _demander(self, adresse: httpx.URL) -> str | httpx.URL:
        """Le texte de la page, ou l'adresse où elle redirige. Réessaie si le site est en panne."""
        cause = ""
        for essai in range(REESSAIS + 1):
            if essai:
                self._dormir(_attente(essai))
            self._respecter_delai()
            try:
                with self._http.stream("GET", adresse) as reponse:
                    if reponse.status_code < 500:
                        return self._traiter(adresse, reponse)
                    cause = str(reponse.status_code)
                    voulue = reponse.headers.get("retry-after")
                    if voulue and not (voulue.isdecimal() and int(voulue) <= _attente(essai + 1)):
                        break  # le site demande d'attendre plus longtemps : on repassera
            except httpx.TransportError as erreur:
                cause = type(erreur).__name__
            except (httpx.DecodingError, httpx.InvalidURL) as erreur:  # InvalidURL : redirection vers « mailto: »…
                raise PageIndisponible(f"réponse illisible : {adresse}") from erreur
            finally:
                self._derniere = self._horloge()
        journal.warning("source_indisponible site=%s cause=%s essais=%d", adresse.host, cause, essai + 1)
        raise SourceIndisponible(f"{cause} sur {adresse}")

    def _traiter(self, adresse: httpx.URL, reponse: httpx.Response) -> str | httpx.URL:
        statut = reponse.status_code
        if statut in REFUS:
            self._refuser(f"{statut} sur {adresse}")
        if reponse.has_redirect_location:
            try:
                return adresse.join(reponse.headers["location"])
            except httpx.InvalidURL as erreur:
                raise PageIndisponible(f"redirection invalide : {adresse}") from erreur
        if statut != 200:
            raise PageIndisponible(f"{statut} sur {adresse}", statut)
        contenu = bytearray()
        for morceau in reponse.iter_bytes():
            contenu += morceau
            if len(contenu) > TAILLE_MAX:
                raise PageIndisponible(f"page trop lourde : {adresse}")
        return contenu.decode("utf-8-sig", "replace")  # « sig » : un BOM cacherait la première règle de robots.txt

    def _respecter_delai(self) -> None:
        if self._derniere is not None:
            reste = self._derniere + self._delai - self._horloge()
            if reste > 0:
                self._dormir(reste)

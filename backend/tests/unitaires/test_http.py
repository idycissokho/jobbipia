"""Client HTTP poli : aucun appel réel, aucune attente réelle (transport et horloge simulés)."""

import logging
from collections.abc import Callable
from itertools import pairwise

import httpx
import pytest

from jobbip.collecte.http import TAILLE_MAX, AccesRefuse, ClientPoli, PageIndisponible, SourceIndisponible

RACINE = "https://exemple.sn"
Reponse = httpx.Response | Exception


class Horloge:
    def __init__(self) -> None:
        self.t = 100.0

    def __call__(self) -> float:
        return self.t

    def dormir(self, secondes: float) -> None:
        self.t += secondes


class FauxSite:
    """Répond depuis un dictionnaire chemin -> réponses successives ; la dernière est répétée."""

    def __init__(self, robots: Reponse | str = "", **pages: list[Reponse]) -> None:
        self.horloge = Horloge()
        self.demandes: list[tuple[float, httpx.Request]] = []
        self.pages: dict[str, list[Reponse]] = {f"/{nom}": list(r) for nom, r in pages.items()}
        self.pages["/robots.txt"] = [httpx.Response(200, text=robots) if isinstance(robots, str) else robots]

    def __call__(self, requete: httpx.Request) -> httpx.Response:
        self.demandes.append((self.horloge.t, requete))
        reponses = self.pages.get(requete.url.path, [httpx.Response(200, text="ok")])
        reponse = reponses.pop(0) if len(reponses) > 1 else reponses[0]
        if isinstance(reponse, Exception):
            raise reponse
        return httpx.Response(reponse.status_code, headers=reponse.headers, content=reponse.content)

    @property
    def chemins(self) -> list[str]:
        return [r.url.path for _, r in self.demandes]

    def client(self, delai: float = 3) -> ClientPoli:
        h = self.horloge
        return ClientPoli(RACINE, delai=delai, transport=httpx.MockTransport(self), horloge=h, dormir=h.dormir)


def code(statut: int, **entetes: str) -> httpx.Response:
    return httpx.Response(statut, headers=entetes)


# --- robots.txt ---


@pytest.mark.parametrize("interdite", ["/admin", "/compte/annonces", "/ml/cvs/awa", "/resume/awa"])
def test_une_url_interdite_n_est_jamais_demandee(interdite: str) -> None:
    site = FauxSite(
        "User-agent: *\nDisallow: /admin\nDisallow: /compte/*\nDisallow: /*/cvs/\n\nUser-agent: *\nDisallow: /resume/"
    )
    client = site.client()
    with pytest.raises(PageIndisponible, match=r"robots\.txt"):
        client.page(RACINE + interdite)
    assert site.chemins == ["/robots.txt"]
    assert client.page(RACINE + "/emploi") == "ok"  # le reste du site reste lisible


def test_une_redirection_vers_une_url_interdite_n_est_pas_suivie() -> None:
    site = FauxSite("User-agent: *\nDisallow: /prive", offre=[code(302, location="/prive/1")])
    with pytest.raises(PageIndisponible, match=r"robots\.txt"):
        site.client().page(RACINE + "/offre")
    assert site.chemins == ["/robots.txt", "/offre"]


def test_robots_txt_lu_une_seule_fois_et_avant_tout() -> None:
    site = FauxSite()
    client = site.client()
    client.page(RACINE + "/a")
    client.page(RACINE + "/b")
    assert site.chemins == ["/robots.txt", "/a", "/b"]


def test_robots_txt_absent_autorise_la_lecture() -> None:
    assert FauxSite(code(404)).client().page(RACINE + "/a") == "ok"


@pytest.mark.parametrize(
    ("robots", "erreur"),
    [(code(503), SourceIndisponible), (code(403), AccesRefuse), (httpx.ConnectError("x"), SourceIndisponible)],
)
def test_robots_txt_illisible_on_ne_collecte_pas(robots: Reponse, erreur: type[Exception]) -> None:
    site = FauxSite(robots)
    with pytest.raises(erreur):
        site.client().page(RACINE + "/a")
    assert set(site.chemins) == {"/robots.txt"}


# --- délai et identité ---


def ecarts(site: FauxSite) -> list[float]:
    instants = [t for t, _ in site.demandes]
    return [b - a for a, b in pairwise(instants)]


@pytest.mark.parametrize("delai", [3, 10])
def test_delai_minimum_entre_deux_requetes(delai: float) -> None:
    site = FauxSite()
    client = site.client(delai)
    for chemin in "abc":
        client.page(f"{RACINE}/{chemin}")
    assert ecarts(site) == [delai] * 3


def test_delai_par_defaut_de_trois_secondes() -> None:
    site = FauxSite()
    h = site.horloge
    ClientPoli(RACINE, transport=httpx.MockTransport(site), horloge=h, dormir=h.dormir).page(RACINE + "/a")
    assert ecarts(site) == [3]


def test_pas_d_attente_inutile_si_le_delai_est_deja_passe() -> None:
    site = FauxSite()
    client = site.client()
    client.page(RACINE + "/a")
    site.horloge.t += 60
    avant = site.horloge.t
    client.page(RACINE + "/b")
    assert site.horloge.t == avant


def test_le_crawl_delay_du_site_est_respecte_s_il_est_plus_long() -> None:
    site = FauxSite("User-agent: *\nCrawl-delay: 20")
    client = site.client()
    client.page(RACINE + "/a")
    client.page(RACINE + "/b")
    assert ecarts(site) == [20, 20]


def test_le_user_agent_identifie_jobbip_ia() -> None:
    site = FauxSite()
    site.client().page(RACINE + "/a")
    agents = [r.headers["user-agent"] for _, r in site.demandes]
    assert all(a.startswith("JobBipIA/") and "@" not in a for a in agents)


# --- pannes ---


@pytest.mark.parametrize("panne", [code(500), code(503), httpx.ConnectError("x"), httpx.ReadTimeout("x")])
def test_trois_reessais_de_plus_en_plus_espaces(panne: Reponse) -> None:
    site = FauxSite(a=[panne])
    with pytest.raises(SourceIndisponible):
        site.client(delai=1).page(RACINE + "/a")
    assert site.chemins.count("/a") == 4  # 1 essai + 3 réessais
    attentes = ecarts(site)[1:]
    assert attentes == sorted(set(attentes))


def test_les_reessais_respectent_le_delai() -> None:
    site = FauxSite(a=[code(500)])
    with pytest.raises(SourceIndisponible):
        site.client(delai=30).page(RACINE + "/a")
    assert min(ecarts(site)) >= 30


def test_une_panne_passagere_est_rattrapee() -> None:
    site = FauxSite(a=[code(502), httpx.ConnectError("x"), httpx.Response(200, text="enfin")])
    assert site.client().page(RACINE + "/a") == "enfin"


def test_des_timeouts_sont_fixes() -> None:
    site = FauxSite()
    site.client().page(RACINE + "/a")
    timeouts = site.demandes[-1][1].extensions["timeout"]
    assert timeouts["connect"] == 5 and timeouts["read"] == 15


# --- refus du site ---


@pytest.mark.parametrize("statut", [401, 403, 429])
def test_un_refus_arrete_la_source_sans_reessai(statut: int, caplog: pytest.LogCaptureFixture) -> None:
    site = FauxSite(a=[code(statut)])
    client = site.client()
    with caplog.at_level(logging.WARNING), pytest.raises(AccesRefuse, match=str(statut)):
        client.page(RACINE + "/a")
    with pytest.raises(AccesRefuse):
        client.page(RACINE + "/b")
    assert site.chemins == ["/robots.txt", "/a"]  # plus aucune requête après le refus
    assert "exemple.sn" in caplog.text and str(statut) in caplog.text


# --- entrées hostiles ---


@pytest.mark.parametrize(
    "url",
    [
        "http://exemple.sn/a",
        "https://autre.sn/a",
        "https://exemple.sn.pirate.sn/a",
        "file:///etc/hosts",
        "https://exemple.sn:8443/a",
    ],
)
def test_seulement_https_et_le_site_prevu(url: str) -> None:
    site = FauxSite()
    with pytest.raises(PageIndisponible):
        site.client().page(url)
    assert site.demandes == []


@pytest.mark.parametrize("cible", ["https://autre.sn/a", "http://169.254.169.254/", "http://exemple.sn/b"])
def test_une_redirection_hors_du_site_est_refusee(cible: str) -> None:
    site = FauxSite(a=[code(301, location=cible)])
    with pytest.raises(PageIndisponible):
        site.client().page(RACINE + "/a")
    assert site.chemins == ["/robots.txt", "/a"]


def test_une_redirection_dans_le_site_est_suivie() -> None:
    site = FauxSite(a=[code(301, location="/b")], b=[httpx.Response(200, text="ici")])
    assert site.client().page(RACINE + "/a") == "ici"
    assert ecarts(site) == [3, 3]


def test_une_boucle_de_redirections_s_arrete() -> None:
    site = FauxSite(a=[code(302, location="/a")])
    with pytest.raises(PageIndisponible):
        site.client().page(RACINE + "/a")
    assert len(site.demandes) < 10


def test_une_page_trop_lourde_est_refusee() -> None:
    site = FauxSite(a=[httpx.Response(200, content=b"x" * (TAILLE_MAX + 1))])
    with pytest.raises(PageIndisponible, match="lourde"):
        site.client().page(RACINE + "/a")


def test_une_page_absente_n_arrete_pas_la_source() -> None:
    site = FauxSite(a=[code(404)])
    client = site.client()
    with pytest.raises(PageIndisponible, match="404"):
        client.page(RACINE + "/a")
    assert site.chemins.count("/a") == 1
    assert client.page(RACINE + "/b") == "ok"


def test_accents_dans_l_adresse_et_texte_mal_encode() -> None:
    site = FauxSite()
    appel: Callable[[str], str] = site.client().page
    site.pages["/télévendeur–dakar"] = [httpx.Response(200, content="Thiès ".encode() + b"\xff")]
    assert appel(RACINE + "/télévendeur–dakar") == "Thiès �"


# --- cas trouvés à la relecture ---


def test_robots_txt_avec_bom_est_respecte() -> None:
    site = FauxSite(httpx.Response(200, content=b"\xef\xbb\xbfUser-agent: *\nDisallow: /prive"))
    with pytest.raises(PageIndisponible, match=r"robots\.txt"):
        site.client().page(RACINE + "/prive")
    assert site.chemins == ["/robots.txt"]


@pytest.mark.parametrize("cible", ["mailto:awa@exemple.sn", "tel:338000000", "javascript:alert(1)", "https://[", ""])
def test_une_redirection_vers_autre_chose_qu_une_page_est_refusee(cible: str) -> None:
    site = FauxSite(a=[code(302, location=cible)])
    with pytest.raises(PageIndisponible):
        site.client().page(RACINE + "/a")


def test_un_crawl_delay_demesure_fait_renoncer_au_lieu_d_attendre() -> None:
    site = FauxSite("User-agent: *\nCrawl-delay: 86400")
    client = site.client()
    for _ in range(2):
        with pytest.raises(AccesRefuse, match="86400"):
            client.page(RACINE + "/a")
    assert site.chemins == ["/robots.txt"] and site.horloge.t == 100


def test_le_request_rate_du_site_est_respecte() -> None:
    site = FauxSite("User-agent: *\nRequest-rate: 2/40")
    client = site.client()
    client.page(RACINE + "/a")
    client.page(RACINE + "/b")
    assert ecarts(site) == [20, 20]


@pytest.mark.parametrize("attente", ["3600", "Fri, 11 Dec 2026 08:00:00 GMT"])
def test_pas_de_reessai_si_le_site_demande_une_longue_attente(attente: str) -> None:
    site = FauxSite(a=[code(503, **{"retry-after": attente})])
    with pytest.raises(SourceIndisponible):
        site.client().page(RACINE + "/a")
    assert site.chemins.count("/a") == 1

"""Ce que les gens nous écrivent sur WhatsApp : leur code de confirmation, STOP, ou LIEN pour se connecter."""

import hashlib
import hmac
import json
import logging
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from jobbip.domaine.contacts import DejaRelie, NumeroConfirme
from jobbip.domaine.ports import DepotContacts, DepotIndisponible
from jobbip.matching import norm

ARRET = {"stop", "arret", "arreter", "arretez", "desabonner"}
LIEN = "lien"
OUI = "oui"
DEJA_RELIE = (
    "Ce numéro est déjà relié à un autre compte JobBip. Réponds OUI pour le relier à ce nouveau compte, "
    "à la place de l’ancien. Pour retrouver l’ancien, écris LIEN."
)
MERCI = "Merci{prenom}, ton numéro est confirmé. Je t’écris au plus une fois par jour. Réponds STOP pour arrêter."
CODE = re.compile(r"\bjobbip\s+([0-9a-f]{8})\b", re.IGNORECASE)
journal = logging.getLogger(__name__)


def signature_valable(secret: str, corps: bytes, signature: str) -> bool:
    """Seul Meta connaît le secret : sans cette vérification, n'importe qui pourrait confirmer un numéro."""
    attendue = "sha256=" + hmac.new(secret.encode(), corps, hashlib.sha256).hexdigest()
    return hmac.compare_digest(attendue.encode(), signature.encode())


@dataclass(frozen=True, slots=True)
class Reponse:
    """À envoyer après avoir répondu à Meta : sinon, trop lent, il renverrait le message."""

    telephone: str = field(repr=False)
    texte: str = field(repr=False)  # peut contenir un lien de connexion


class Interrompu(Exception):
    """La base est tombée en route ; Meta renverra tout. Les réponses déjà prêtes doivent partir quand même."""

    def __init__(self, reponses: list[Reponse]) -> None:
        super().__init__("base indisponible pendant la lecture d'un message WhatsApp")
        self.reponses = reponses


def _valeurs(corps: bytes) -> Iterator[dict[str, Any]]:
    try:
        for entree in json.loads(corps)["entry"]:
            for changement in entree["changes"]:
                if isinstance(changement["value"], dict):
                    yield changement["value"]
    except (ValueError, KeyError, TypeError):
        journal.warning("WhatsApp : message illisible, ignoré")


class Reception:
    def __init__(
        self,
        contacts: DepotContacts,
        lien_pour: Callable[[str], str | None] = lambda telephone: None,
        horloge: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        """`lien_pour` : le message qui contient un lien de connexion, ou None si le numéro n'est pas confirmé."""
        self._contacts = contacts
        self._lien_pour = lien_pour
        self._horloge = horloge

    def traiter(self, corps: bytes) -> list[Reponse]:
        """Les réponses à envoyer. Base en panne : `Interrompu` porte celles déjà prêtes."""
        reponses: list[Reponse] = []
        try:
            self._lire(corps, reponses)
        except DepotIndisponible as e:
            raise Interrompu(reponses) from e
        return reponses

    def _lire(self, corps: bytes, reponses: list[Reponse]) -> None:
        for valeur in _valeurs(corps):
            for message in valeur.get("messages") or []:
                try:
                    telephone, texte = f"+{message['from']}", message["text"]["body"]
                except (KeyError, TypeError):  # photo, message vocal, numéro caché
                    continue
                if isinstance(telephone, str) and isinstance(texte, str):
                    reponse = self._message(telephone, texte)
                    if reponse:
                        reponses.append(Reponse(telephone, reponse))
            for statut in valeur.get("statuses") or []:
                if isinstance(statut, dict) and statut.get("status") == "failed":
                    codes = [e.get("code") for e in statut.get("errors") or [] if isinstance(e, dict)]
                    journal.error("WhatsApp : bip non remis, codes %s", codes)

    @staticmethod
    def _merci(confirme: NumeroConfirme) -> str | None:
        journal.info("WhatsApp : numéro confirmé")
        if not confirme.a_remercier:
            return None
        return MERCI.format(prenom=f" {confirme.prenom}" if confirme.prenom else "")

    def _message(self, telephone: str, texte: str) -> str | None:
        """La réponse à envoyer, s'il y en a une."""
        code = CODE.search(texte)
        mot = norm(texte).strip(" .!")
        if code:
            confirme = self._contacts.confirmer(telephone, code[1].lower(), self._horloge())
            if confirme is None:
                journal.warning("WhatsApp : code refusé")
                return None
            if isinstance(confirme, DejaRelie):
                journal.info("WhatsApp : numéro déjà relié à un autre compte, OUI attendu")
                return DEJA_RELIE
            return self._merci(confirme)
        if mot == OUI:
            transfere = self._contacts.transferer(telephone, self._horloge())
            journal.info("WhatsApp : OUI %s", "accepté" if transfere else "sans demande en cours")
            return self._merci(transfere) if transfere else None
        if mot in ARRET:
            self._contacts.arreter_numero(telephone, self._horloge())
            journal.info("WhatsApp : bips arrêtés à la demande de la personne")
        elif mot == LIEN:
            lien = self._lien_pour(telephone)
            journal.info("WhatsApp : lien de connexion %s", "envoyé" if lien else "refusé")
            return lien
        return None

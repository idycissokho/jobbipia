"""Ce que les gens nous écrivent sur WhatsApp : leur code de confirmation, ou STOP."""

import hashlib
import hmac
import json
import logging
import re
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from typing import Any

from jobbip.domaine.ports import DepotContacts
from jobbip.matching import norm

ARRET = {"stop", "arret", "arreter", "arretez", "desabonner"}
CODE = re.compile(r"\bjobbip\s+([0-9a-f]{8})\b", re.IGNORECASE)
journal = logging.getLogger(__name__)


def signature_valable(secret: str, corps: bytes, signature: str) -> bool:
    """Seul Meta connaît le secret : sans cette vérification, n'importe qui pourrait confirmer un numéro."""
    attendue = "sha256=" + hmac.new(secret.encode(), corps, hashlib.sha256).hexdigest()
    return hmac.compare_digest(attendue.encode(), signature.encode())


def _valeurs(corps: bytes) -> Iterator[dict[str, Any]]:
    try:
        for entree in json.loads(corps)["entry"]:
            for changement in entree["changes"]:
                if isinstance(changement["value"], dict):
                    yield changement["value"]
    except (ValueError, KeyError, TypeError):
        journal.warning("WhatsApp : message illisible, ignoré")


class Reception:
    def __init__(self, contacts: DepotContacts, horloge: Callable[[], datetime] = lambda: datetime.now(UTC)) -> None:
        self._contacts = contacts
        self._horloge = horloge

    def traiter(self, corps: bytes) -> None:
        for valeur in _valeurs(corps):
            for message in valeur.get("messages") or []:
                try:
                    self._message(f"+{message['from']}", message["text"]["body"])
                except (KeyError, TypeError):  # photo, message vocal, numéro caché
                    continue
            for statut in valeur.get("statuses") or []:
                if isinstance(statut, dict) and statut.get("status") == "failed":
                    codes = [e.get("code") for e in statut.get("errors") or [] if isinstance(e, dict)]
                    journal.error("WhatsApp : bip non remis, codes %s", codes)

    def _message(self, telephone: str, texte: str) -> None:
        code = CODE.search(texte)
        if code:
            if self._contacts.confirmer(telephone, code[1].lower(), self._horloge()):
                journal.info("WhatsApp : numéro confirmé")
            else:
                journal.warning("WhatsApp : code refusé")
        elif norm(texte).strip(" .!") in ARRET:
            self._contacts.arreter_numero(telephone, self._horloge())
            journal.info("WhatsApp : bips arrêtés à la demande de la personne")

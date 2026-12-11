"""Inscription et connexion par lien magique : aucun mot de passe."""

import hashlib
import logging
import secrets
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from jobbip.domaine.comptes import Inscription, LienInvalide, Message, NouveauLien, NouvelleSession
from jobbip.domaine.ports import Courrier, DepotComptes, EnvoiImpossible, EnvoiIncertain

DUREE_LIEN = timedelta(minutes=15)
DUREE_SESSION = timedelta(days=30)
OBJET = "Ton lien pour entrer sur JobBip IA"
TEXTE = """Bonjour {prenom},

Ouvre ce lien pour confirmer ton adresse et entrer sur JobBip IA :
{lien}

Il marche une seule fois, pendant {minutes} minutes.
Si tu n'as rien demandé, ignore ce message."""

journal = logging.getLogger(__name__)


def empreinte(jeton: str) -> str:
    """Le jeton est déjà aléatoire (256 bits) : un hachage simple suffit."""
    return hashlib.sha256(jeton.encode()).hexdigest()


class Comptes:
    def __init__(
        self,
        depot: DepotComptes,
        courrier: Courrier,
        url_site: str,
        horloge: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._depot = depot
        self._courrier = courrier
        self._url_site = url_site
        self.horloge = horloge

    def inscrire(self, inscription: Inscription) -> Message | None:
        """Le mail à envoyer. Si le compte existe déjà, c'est un simple lien de connexion."""
        return self._preparer(inscription.email, lambda lien: self._depot.inscrire(inscription, lien))

    def demander_lien(self, email: str) -> Message | None:
        """Le mail à envoyer, ou None si l'adresse est inconnue : l'appelant ne doit pas le montrer."""
        return self._preparer(email, lambda lien: self._depot.ajouter_lien(email, lien))

    def _preparer(self, email: str, enregistrer: Callable[[NouveauLien], str | None]) -> Message | None:
        maintenant = self.horloge()
        self._depot.purger(maintenant)
        jeton = secrets.token_urlsafe(32)
        prenom = enregistrer(NouveauLien(empreinte(jeton), maintenant, maintenant + DUREE_LIEN))
        if prenom is None:
            return None
        # après « # », le jeton ne part ni dans les journaux des serveurs ni dans l'en-tête Referer
        lien = f"{self._url_site}/connexion#jeton={jeton}"
        minutes = int(DUREE_LIEN.total_seconds() // 60)
        return Message(email, OBJET, TEXTE.format(prenom=prenom, lien=lien, minutes=minutes))

    def envoyer(self, message: Message) -> None:
        """Une panne est notée ; la personne peut redemander un lien."""
        try:
            self._courrier.envoyer(message)
        except (EnvoiImpossible, EnvoiIncertain) as e:
            journal.error("connexion : mail non envoyé (%s)", e)

    def ouvrir_session(self, jeton: str) -> str:
        """Échange le lien reçu par mail contre une session ; renvoie le jeton à mettre dans le cookie."""
        maintenant = self.horloge()
        session = secrets.token_urlsafe(32)
        nouvelle = NouvelleSession(empreinte(session), maintenant, maintenant + DUREE_SESSION)
        if not self._depot.ouvrir_session(empreinte(jeton), nouvelle):
            journal.warning("connexion refusée : lien inconnu, déjà utilisé ou expiré")
            raise LienInvalide
        journal.info("connexion réussie")
        return session

    def utilisateur(self, session: str) -> int | None:
        return self._depot.utilisateur(empreinte(session), self.horloge())

    def fermer_session(self, session: str) -> None:
        self._depot.fermer_session(empreinte(session))

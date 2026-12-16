"""Inscription et connexion par lien magique : aucun mot de passe."""

import hashlib
import logging
import secrets
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from jobbip.domaine.comptes import Inscription, LienInvalide, Message, Mission, NouveauLien, NouvelleSession
from jobbip.domaine.ports import Courrier, DepotComptes, EnvoiImpossible, EnvoiIncertain

DUREE_LIEN = timedelta(minutes=15)
DUREE_SESSION = timedelta(days=30)
OBJET = "Ton lien pour entrer sur JobBip IA"
TEXTE = """Bonjour {prenom},

Ouvre ce lien pour confirmer ton adresse et entrer sur JobBip IA :
{lien}

Il marche une seule fois, pendant {minutes} minutes.
Si tu n'as rien demandé, ignore ce message."""
TEXTE_WHATSAPP = """Bonjour {prenom}, voici ton lien pour entrer sur JobBip IA :
{lien}

Il marche une seule fois, pendant {minutes} minutes. Si tu n'as rien demandé, ignore ce message."""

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
        texte = self._texte_du_lien(enregistrer, TEXTE)
        return Message(email, OBJET, texte) if texte else None

    def lien_par_numero(self, telephone: str) -> str | None:
        """« LIEN » reçu sur WhatsApp : le message à renvoyer, ou None si le numéro n'est pas confirmé."""
        return self._texte_du_lien(lambda lien: self._depot.ajouter_lien_numero(telephone, lien), TEXTE_WHATSAPP)

    def _texte_du_lien(self, enregistrer: Callable[[NouveauLien], str | None], modele: str) -> str | None:
        maintenant = self.horloge()
        self._depot.purger(maintenant)
        jeton = secrets.token_urlsafe(32)
        prenom = enregistrer(NouveauLien(empreinte(jeton), maintenant, maintenant + DUREE_LIEN))
        if prenom is None:
            return None
        # après « # », le jeton ne part ni dans les journaux des serveurs ni dans l'en-tête Referer
        lien = f"{self._url_site}/connexion#jeton={jeton}"
        minutes = int(DUREE_LIEN.total_seconds() // 60)
        return modele.format(prenom=prenom, lien=lien, minutes=minutes)

    def creer_mission(self, mission: Mission) -> tuple[str, int]:
        """Crée le compte à confirmer et sa session ; renvoie le jeton à mettre dans le cookie et le compte."""
        maintenant = self.horloge()
        self._depot.purger(maintenant)
        session = secrets.token_urlsafe(32)
        nouvelle = NouvelleSession(empreinte(session), maintenant, maintenant + DUREE_SESSION)
        identifiant = self._depot.creer_avec_numero(mission, nouvelle)
        journal.info("mission créée, numéro à confirmer")
        return session, identifiant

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

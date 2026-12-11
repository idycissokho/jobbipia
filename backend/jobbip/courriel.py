"""Envoi des mails par SMTP, avec n'importe quel fournisseur."""

import smtplib
import ssl
from email.message import EmailMessage

from pydantic import SecretStr

from jobbip.config import CETTE_MACHINE, Configuration
from jobbip.domaine.comptes import Message
from jobbip.domaine.ports import DestinataireRefuse, EnvoiImpossible, EnvoiIncertain

ATTENTE = 10.0  # secondes
PORT_SSL = 465


class CourrierSMTP:
    def __init__(
        self,
        hote: str,
        port: int,
        expediteur: str,
        utilisateur: str | None = None,
        mot_de_passe: SecretStr | None = None,
    ) -> None:
        self._hote = hote
        self._port = port
        self._expediteur = expediteur
        self._utilisateur = utilisateur
        self._mot_de_passe = mot_de_passe

    def envoyer(self, message: Message) -> None:
        connecte = parti = False
        try:
            mail = EmailMessage()
            mail["From"], mail["To"], mail["Subject"] = self._expediteur, message.destinataire, message.objet
            mail.set_content(message.texte)
            if message.html:
                mail.add_alternative(message.html, subtype="html")
            if message.arret:  # bouton « se désabonner » de la boîte mail (RFC 8058)
                mail["List-Unsubscribe"] = f"<{message.arret}>"
                mail["List-Unsubscribe-Post"] = "List-Unsubscribe=One-Click"
            with self._connexion() as serveur:
                if self._utilisateur and self._mot_de_passe:
                    serveur.login(self._utilisateur, self._mot_de_passe.get_secret_value())
                connecte = True
                serveur.send_message(mail)
                parti = True
        except smtplib.SMTPRecipientsRefused as e:
            definitif = all(code >= 500 for code, _ in e.recipients.values())
            raise (DestinataireRefuse if definitif else EnvoiImpossible)(type(e).__name__) from None
        except (OSError, smtplib.SMTPException, ValueError) as e:
            if parti:  # seul l'au revoir a raté
                return
            if connecte and isinstance(e, smtplib.SMTPServerDisconnected):  # coupure : l'envoi avait commencé
                raise EnvoiIncertain(type(e).__name__) from None
            raise EnvoiImpossible(type(e).__name__) from None  # l'erreur d'origine cite l'adresse

    def _connexion(self) -> smtplib.SMTP:
        """Chiffrée, sauf vers cette machine (Mailpit)."""
        if self._port == PORT_SSL:
            return smtplib.SMTP_SSL(self._hote, self._port, timeout=ATTENTE, context=ssl.create_default_context())
        serveur = smtplib.SMTP(self._hote, self._port, timeout=ATTENTE)
        if self._hote not in CETTE_MACHINE:
            serveur.starttls(context=ssl.create_default_context())
        return serveur


def courrier_configure(config: Configuration) -> CourrierSMTP:
    return CourrierSMTP(
        config.smtp_hote, config.smtp_port, config.smtp_expediteur, config.smtp_utilisateur, config.smtp_mot_de_passe
    )

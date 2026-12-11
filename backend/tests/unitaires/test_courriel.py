"""Envoi SMTP : chiffré dès que le serveur n'est pas sur cette machine."""

import smtplib
from dataclasses import replace
from email.message import EmailMessage
from typing import Any

import pytest
from pydantic import SecretStr

from jobbip.courriel import CourrierSMTP
from jobbip.domaine.comptes import Message
from jobbip.domaine.ports import DestinataireRefuse, EnvoiImpossible, EnvoiIncertain

MESSAGE = Message("awa@exemple.sn", "Ton lien", "Bonjour Awa,\nà bientôt")


class FauxSMTP:
    appels: list[str] = []  # noqa: RUF012 - remis à zéro par la fixture
    recus: list[EmailMessage] = []  # noqa: RUF012
    panne: Exception | None = None
    panne_fin: Exception | None = None

    def __init__(self, hote: str, port: int, *, timeout: float, context: Any = None) -> None:
        assert timeout <= 15
        self.appels.append(f"{type(self).__name__} {hote}:{port}")

    def __enter__(self) -> "FauxSMTP":
        return self

    def __exit__(self, *_: object) -> None:
        if FauxSMTP.panne_fin:
            raise FauxSMTP.panne_fin

    def starttls(self, *, context: Any) -> None:
        assert context.check_hostname
        self.appels.append("starttls")

    def login(self, utilisateur: str, mot_de_passe: str) -> None:
        self.appels.append(f"login {utilisateur}")

    def send_message(self, message: EmailMessage) -> None:
        if FauxSMTP.panne:
            raise FauxSMTP.panne
        self.recus.append(message)


class FauxSMTPSSL(FauxSMTP):
    pass


@pytest.fixture(autouse=True)
def faux_smtp(monkeypatch: pytest.MonkeyPatch) -> None:
    FauxSMTP.appels.clear()
    FauxSMTP.recus.clear()
    FauxSMTP.panne = FauxSMTP.panne_fin = None
    monkeypatch.setattr(smtplib, "SMTP", FauxSMTP)
    monkeypatch.setattr(smtplib, "SMTP_SSL", FauxSMTPSSL)


def test_en_local_le_mail_part_tel_quel() -> None:
    CourrierSMTP("127.0.0.1", 1025, "JobBip IA <bonjour@jobbip.example>").envoyer(MESSAGE)
    assert FauxSMTP.appels == ["FauxSMTP 127.0.0.1:1025"]
    (recu,) = FauxSMTP.recus
    assert (recu["To"], recu["Subject"]) == ("awa@exemple.sn", "Ton lien")
    assert recu["From"] == "JobBip IA <bonjour@jobbip.example>"
    assert recu.get_content().strip() == MESSAGE.texte


@pytest.mark.parametrize(
    ("port", "debut"),
    [(587, ["FauxSMTP smtp.exemple.sn:587", "starttls"]), (465, ["FauxSMTPSSL smtp.exemple.sn:465"])],
)
def test_ailleurs_la_connexion_est_chiffree_avant_le_mot_de_passe(port: int, debut: list[str]) -> None:
    CourrierSMTP("smtp.exemple.sn", port, "a@jobbip.example", "compte", SecretStr("fictif")).envoyer(MESSAGE)
    assert FauxSMTP.appels == [*debut, "login compte"]


@pytest.mark.parametrize(
    "panne", [OSError("awa@exemple.sn"), smtplib.SMTPRecipientsRefused({"awa@exemple.sn": (5, b"")})]
)
def test_une_panne_ne_montre_pas_l_adresse(panne: Exception) -> None:
    FauxSMTP.panne = panne
    with pytest.raises(EnvoiImpossible) as erreur:
        CourrierSMTP("127.0.0.1", 1025, "a@jobbip.example").envoyer(MESSAGE)
    assert "awa" not in str(erreur.value)
    assert erreur.value.__cause__ is None and erreur.value.__suppress_context__


def test_une_coupure_pendant_l_envoi_est_incertaine() -> None:
    FauxSMTP.panne = smtplib.SMTPServerDisconnected("awa@exemple.sn")  # réponse finale perdue
    with pytest.raises(EnvoiIncertain) as erreur:
        CourrierSMTP("127.0.0.1", 1025, "a@jobbip.example").envoyer(MESSAGE)
    assert "awa" not in str(erreur.value)


def test_une_fois_le_mail_accepte_un_mauvais_au_revoir_ne_compte_pas() -> None:
    FauxSMTP.panne_fin = smtplib.SMTPResponseException(421, b"")
    CourrierSMTP("127.0.0.1", 1025, "a@jobbip.example").envoyer(MESSAGE)
    assert len(FauxSMTP.recus) == 1


@pytest.mark.parametrize(("code", "propre"), [(550, True), (451, False)])
def test_une_adresse_refusee_n_est_pas_une_panne(code: int, propre: bool) -> None:
    FauxSMTP.panne = smtplib.SMTPRecipientsRefused({"awa@exemple.sn": (code, b"")})
    with pytest.raises(EnvoiImpossible) as erreur:
        CourrierSMTP("127.0.0.1", 1025, "a@jobbip.example").envoyer(MESSAGE)
    assert isinstance(erreur.value, DestinataireRefuse) is propre


def test_un_bip_a_une_version_mise_en_page_et_un_bouton_se_desabonner() -> None:
    bip = replace(MESSAGE, html="<p>Bonjour</p>", arret="https://jobbip.example/api/arret/1")
    CourrierSMTP("127.0.0.1", 1025, "a@jobbip.example").envoyer(bip)
    (recu,) = FauxSMTP.recus
    assert recu["List-Unsubscribe"] == "<https://jobbip.example/api/arret/1>"
    assert recu["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    assert [p.get_content_type() for p in recu.iter_parts()] == ["text/plain", "text/html"]

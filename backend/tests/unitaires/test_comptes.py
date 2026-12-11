"""Lien magique : secret, court, utilisable une fois ; session de 30 jours."""

import logging
import re
from dataclasses import replace

import pytest

from jobbip.comptes import Comptes
from jobbip.domaine.comptes import CONTRATS, Inscription, LienInvalide, Message
from tests.faux_comptes import DEBUT, FauxCourrier, FauxDepot, Horloge

SITE = "https://jobbip.example"


class Monde:
    def __init__(self) -> None:
        self.depot, self.courrier, self.horloge = FauxDepot(), FauxCourrier(), Horloge()
        self.comptes = Comptes(self.depot, self.courrier, SITE, self.horloge)

    def jeton(self, message: Message | None) -> str:
        assert message is not None
        trouve = re.search(rf"^{re.escape(SITE)}/connexion#jeton=([\w-]+)$", message.texte, re.M)
        assert trouve, message.texte
        return trouve[1]


@pytest.fixture
def monde() -> Monde:
    return Monde()


def awa(ville: str | None = "Dakar") -> Inscription:
    return Inscription(
        prenom="Awa",
        email="awa@exemple.sn",
        metiers=("comptabilite",),
        ville=ville,
        annees=10,
        diplome=3,
        consentement_le=DEBUT,
    )


def test_sans_ville_on_cherche_partout() -> None:
    assert (awa().partout, awa(ville=None).partout) == (False, True)
    assert set(CONTRATS) == {"cdi", "cdd", "stage", "freelance", "interim", "alternance"}


@pytest.mark.parametrize(("annees", "stages"), [(0, True), (1, True), (2, False), (10, False)])
def test_les_stages_ne_sont_proposes_qu_aux_debutants(annees: int, stages: bool) -> None:
    contrats = replace(awa(), annees=annees).contrats
    assert {"cdi", "cdd", "freelance", "interim"} <= set(contrats)
    assert ("stage" in contrats, "alternance" in contrats) == (stages, stages)


def test_le_mail_de_connexion_contient_un_lien_et_rien_de_secret_n_est_garde(monde: Monde) -> None:
    message = monde.comptes.inscrire(awa())
    jeton = monde.jeton(message)
    assert message is not None and message.destinataire == "awa@exemple.sn"
    assert "Bonjour Awa" in message.texte
    assert "15 minutes" in message.texte
    assert len(jeton) >= 43  # 256 bits
    assert jeton not in repr(monde.depot)  # la base ne connaît que son empreinte
    assert jeton not in repr(message)


def test_le_lien_ouvre_une_session_une_seule_fois(monde: Monde) -> None:
    jeton = monde.jeton(monde.comptes.inscrire(awa()))
    session = monde.comptes.ouvrir_session(jeton)
    assert session != jeton
    assert session not in repr(monde.depot)
    assert monde.comptes.utilisateur(session) == 1
    with pytest.raises(LienInvalide):
        monde.comptes.ouvrir_session(jeton)


def test_le_lien_expire_au_bout_de_15_minutes(monde: Monde) -> None:
    premier, second = (monde.jeton(monde.comptes.inscrire(awa())) for _ in range(2))
    monde.horloge.avancer(minutes=14, seconds=59)
    monde.comptes.ouvrir_session(premier)
    monde.horloge.avancer(seconds=1)
    with pytest.raises(LienInvalide):
        monde.comptes.ouvrir_session(second)


def test_un_jeton_invente_est_refuse(monde: Monde) -> None:
    with pytest.raises(LienInvalide):
        monde.comptes.ouvrir_session("invente")
    assert monde.comptes.utilisateur("invente") is None


def test_la_session_dure_30_jours_et_se_ferme(monde: Monde) -> None:
    a, b = (monde.comptes.ouvrir_session(monde.jeton(monde.comptes.inscrire(awa()))) for _ in range(2))
    monde.comptes.fermer_session(a)
    assert monde.comptes.utilisateur(a) is None
    monde.horloge.avancer(days=29)
    assert monde.comptes.utilisateur(b) is not None
    monde.horloge.avancer(days=1)
    assert monde.comptes.utilisateur(b) is None


def test_un_lien_n_est_envoye_qu_a_une_adresse_inscrite(monde: Monde) -> None:
    assert monde.comptes.demander_lien("inconnue@exemple.sn") is None
    monde.comptes.inscrire(awa())
    assert monde.jeton(monde.comptes.demander_lien("awa@exemple.sn"))


def test_chaque_demande_fait_le_menage(monde: Monde) -> None:
    monde.comptes.inscrire(awa())
    monde.comptes.demander_lien("awa@exemple.sn")
    assert monde.depot.purges == [DEBUT, DEBUT]


def test_un_mail_en_panne_est_signale_sans_donnee_personnelle(monde: Monde, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    message = monde.comptes.inscrire(awa())
    assert message is not None
    monde.comptes.envoyer(message)
    monde.courrier.en_panne = True
    monde.comptes.envoyer(message)
    assert monde.courrier.envoyes == [message]
    assert "ConnectionRefusedError" in caplog.text
    assert not re.search(r"awa|exemple\.sn|jeton=", caplog.text, re.I)

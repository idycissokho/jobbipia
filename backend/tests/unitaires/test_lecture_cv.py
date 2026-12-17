"""F29 : du PDF au profil ; la requête vers Gemini est interceptée et ne contient rien qui identifie."""

import json

import httpx
import pytest

from jobbip.cv.gemini import LecteurGemini
from jobbip.domaine.cv import CVRefuse, LectureIndisponible
from jobbip.lecture_cv import LectureCV
from jobbip.metiers import Metiers
from tests.cv_exemples import (
    CV_CLASSIQUE,
    CV_ETIQUETTES,
    CV_SANS_SECTIONS,
    PERSONNEL_CLASSIQUE,
    PERSONNEL_ETIQUETTES,
    pdf,
    pdf_sans_texte,
)

PROFIL = {
    "metier": "commercial terrain",
    "annees": 2,
    "diplome": "bac",
    "competences": ["Excel"],
    "langues": ["Français"],
    "conseils": ["Ajoute ton niveau d'anglais."],
}


def lecture(vues: list[httpx.Request], statut: int = 200) -> LectureCV:
    def gemini(requete: httpx.Request) -> httpx.Response:
        vues.append(requete)
        corps = {"candidates": [{"content": {"parts": [{"text": json.dumps(PROFIL)}]}}]}
        return httpx.Response(statut, json=corps)

    client = httpx.Client(transport=httpx.MockTransport(gemini))
    return LectureCV(LecteurGemini("cle-fictive", "gemini-test", client), Metiers(None))


@pytest.mark.parametrize(
    ("cv", "personnel"), [(CV_CLASSIQUE, PERSONNEL_CLASSIQUE), (CV_ETIQUETTES, PERSONNEL_ETIQUETTES)]
)
def test_aucune_donnee_personnelle_ne_part_vers_lia(cv: str, personnel: list[str]) -> None:
    vues: list[httpx.Request] = []
    faite = lecture(vues).lire(pdf(cv))
    (requete,) = vues
    envoye = requete.content.decode().lower()
    for donnee in personnel:
        assert json.dumps(donnee.lower())[1:-1] not in envoye, donnee
        assert donnee.lower() not in faite.envoye.lower(), donnee


def test_le_profil_lu_et_le_metier_reconnu() -> None:
    faite = lecture([]).lire(pdf(CV_CLASSIQUE))
    assert faite.profil.metier == "commercial terrain"
    assert faite.reconnaissance.metier == "commercial"
    assert "Commerciale terrain, Exemple SARL" in faite.envoye  # ce qui est parti, montré à la personne


@pytest.mark.parametrize(
    ("octets", "raison"),
    [(pdf_sans_texte(), "scan"), (pdf(CV_SANS_SECTIONS + "x" * 100), "sections"), (b"pas un pdf", "pas_pdf")],
)
def test_rien_ne_part_quand_le_cv_ne_se_lit_pas(octets: bytes, raison: str) -> None:
    vues: list[httpx.Request] = []
    with pytest.raises(CVRefuse) as refus:
        lecture(vues).lire(octets)
    assert refus.value.raison == raison
    assert vues == []


def test_gemini_en_panne() -> None:
    with pytest.raises(LectureIndisponible):
        lecture([], statut=503).lire(pdf(CV_CLASSIQUE))

"""F29 par l'API, avec une vraie base : lu sans compte et sans rien garder ; gardé chiffré, à soi seul."""

import base64
import json
import logging
import os

import httpx
import pytest
from sqlalchemy import Engine, text

from jobbip.cv.coffre import Coffre
from jobbip.cv.gemini import LecteurGemini
from jobbip.lecture_cv import CVs, LectureCV
from jobbip.metiers import Metiers
from jobbip.persistance.cvs import DepotCVsSQL
from tests.cv_exemples import CV_CLASSIQUE, PERSONNEL_CLASSIQUE, pdf, pdf_sans_texte
from tests.integration.test_profil_offres import Appli, lignes

PROFIL_LU = {
    "metier": "commercial terrain",
    "annees": 2,
    "diplome": "bac",
    "competences": ["Excel", "Négociation"],
    "langues": ["Français", "Wolof"],
    "conseils": ["Donne un résultat en chiffres."],
}
PDF = {"Content-Type": "application/pdf"}


class FauxGemini:
    def __init__(self) -> None:
        self.recus: list[httpx.Request] = []
        self.statut = 200

    def __call__(self, requete: httpx.Request) -> httpx.Response:
        self.recus.append(requete)
        corps = {"candidates": [{"content": {"parts": [{"text": json.dumps(PROFIL_LU)}]}}]}
        return httpx.Response(self.statut, json=corps)


@pytest.fixture
def gemini() -> FauxGemini:
    return FauxGemini()


@pytest.fixture
def appli(base: Engine, gemini: FauxGemini) -> Appli:
    client = httpx.Client(transport=httpx.MockTransport(gemini))
    cle = base64.urlsafe_b64encode(os.urandom(32)).decode()
    return Appli(
        base,
        lecture_cv=LectureCV(LecteurGemini("cle-fictive", "gemini-test", client), Metiers(None)),
        cvs=CVs(DepotCVsSQL(base), Coffre(cle)),
    )


def test_la_lecture_est_disponible(appli: Appli, base: Engine) -> None:
    assert appli.visiteur().get("/cv/lecture").json() == {"disponible": True}
    assert Appli(base).visiteur().get("/cv/lecture").json() == {"disponible": False}


def test_lire_un_cv_sans_compte_ne_garde_rien(
    appli: Appli, gemini: FauxGemini, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    visiteur = appli.visiteur()
    reponse = visiteur.post("/cv/lire", content=pdf(CV_CLASSIQUE), headers=PDF)
    assert reponse.status_code == 200
    lu = reponse.json()
    assert lu["metier"] == "commercial" and lu["metier_texte"] == "commercial terrain"
    assert (lu["annees_experience"], lu["diplome"]) == (2, "bac")
    assert lu["conseils"] == ["Donne un résultat en chiffres."]
    assert "Commerciale terrain, Exemple SARL" in lu["envoye"]
    for donnee in PERSONNEL_CLASSIQUE:
        assert donnee.lower() not in lu["envoye"].lower()
        assert donnee.lower() not in gemini.recus[0].content.decode().lower()
    assert not reponse.cookies and not visiteur.cookies
    assert (lignes(appli.base, "utilisateurs"), lignes(appli.base, "cvs")) == (0, 0)
    journal = caplog.text.lower()
    assert "commerciale terrain" not in journal and "awa" not in journal


@pytest.mark.parametrize(
    ("octets", "entete", "attendu"),
    [
        (pdf_sans_texte(), PDF, "scan"),
        (b"pas un pdf", PDF, "PDF"),
        (pdf(CV_CLASSIQUE), {"Content-Type": "image/png"}, "PDF"),
    ],
)
def test_un_fichier_illisible_ne_part_pas(
    appli: Appli, gemini: FauxGemini, octets: bytes, entete: dict[str, str], attendu: str
) -> None:
    reponse = appli.visiteur().post("/cv/lire", content=octets, headers=entete)
    assert reponse.status_code == 422
    assert attendu in reponse.json()["erreurs"]["fichier"]
    assert gemini.recus == []


def test_un_fichier_trop_lourd(appli: Appli, gemini: FauxGemini) -> None:
    reponse = appli.visiteur().post("/cv/lire", content=b"%PDF-1.4\n" + b"0" * 2_100_000, headers=PDF)
    assert reponse.status_code == 413
    assert gemini.recus == []


def test_gemini_en_panne(appli: Appli, gemini: FauxGemini) -> None:
    gemini.statut = 429
    reponse = appli.visiteur().post("/cv/lire", content=pdf(CV_CLASSIQUE), headers=PDF)
    assert reponse.status_code == 503
    assert "Remplis ton profil toi-même" in reponse.json()["message"]


def test_sans_gemini_la_lecture_est_refusee(base: Engine) -> None:
    reponse = Appli(base).visiteur().post("/cv/lire", content=pdf(CV_CLASSIQUE), headers=PDF)
    assert reponse.status_code == 503


@pytest.mark.parametrize(("methode", "chemin"), [("GET", "/cv"), ("PUT", "/cv"), ("DELETE", "/cv")])
def test_sans_compte_pas_de_fichier(appli: Appli, methode: str, chemin: str) -> None:
    reponse = appli.visiteur().request(methode, chemin, content=pdf(CV_CLASSIQUE), headers=PDF)
    assert reponse.status_code == 401


def test_garder_telecharger_et_supprimer_son_cv(appli: Appli) -> None:
    awa = appli.connecter()
    fichier = pdf(CV_CLASSIQUE)
    assert awa.put("/cv", content=fichier, headers=PDF).status_code == 204
    with appli.base.connect() as c:
        chiffre = bytes(c.scalar(text("SELECT chiffre FROM cvs")))
    assert b"%PDF" not in chiffre and b"Diop" not in chiffre  # chiffré par l'application
    assert awa.get("/profil").json()["cv"] is True

    telecharge = awa.get("/cv")
    assert telecharge.status_code == 200
    assert telecharge.content == fichier
    assert telecharge.headers["content-type"] == "application/pdf"
    assert telecharge.headers["content-disposition"] == 'attachment; filename="mon-cv.pdf"'

    autre = pdf(CV_CLASSIQUE.replace("Excel", "Word"))
    assert awa.put("/cv", content=autre, headers=PDF).status_code == 204  # remplacé, pas ajouté
    assert awa.get("/cv").content == autre and lignes(appli.base, "cvs") == 1

    assert awa.delete("/cv").status_code == 204
    assert awa.get("/cv").status_code == 404
    assert awa.get("/profil").json()["cv"] is False


def test_chacun_ne_voit_que_son_cv(appli: Appli) -> None:
    awa = appli.connecter()
    assert awa.put("/cv", content=pdf(CV_CLASSIQUE), headers=PDF).status_code == 204
    moussa = appli.connecter("Moussa")
    assert moussa.get("/cv").status_code == 404
    assert moussa.delete("/cv").status_code == 204
    assert awa.get("/cv").status_code == 200


def test_un_scan_nest_pas_garde(appli: Appli) -> None:
    awa = appli.connecter()
    assert awa.put("/cv", content=pdf_sans_texte(), headers=PDF).status_code == 422
    assert lignes(appli.base, "cvs") == 0


def test_supprimer_son_compte_efface_son_cv(appli: Appli) -> None:
    awa = appli.connecter()
    assert awa.put("/cv", content=pdf(CV_CLASSIQUE), headers=PDF).status_code == 204
    assert awa.delete("/profil").status_code == 204
    assert lignes(appli.base, "cvs") == 0


def test_la_ligne_dune_autre_personne_ne_se_dechiffre_pas(appli: Appli) -> None:
    awa = appli.connecter()
    moussa = appli.connecter("Moussa")
    assert awa.put("/cv", content=pdf(CV_CLASSIQUE), headers=PDF).status_code == 204
    with appli.base.begin() as c:  # quelqu'un recopie la ligne d'Awa sous le compte de Moussa
        c.execute(text("INSERT INTO cvs SELECT 2, chiffre, garde_le FROM cvs WHERE utilisateur_id = 1"))
    reponse = moussa.get("/cv")
    assert reponse.status_code == 500
    assert b"%PDF" not in reponse.content

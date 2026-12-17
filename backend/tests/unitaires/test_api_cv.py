"""F29 : la lecture du CV a sa propre limite, qui ne prend rien sur l'inscription ni sur le métier."""

import base64
import json
import os

import httpx
from fastapi.testclient import TestClient

from jobbip.api.dependances import Services
from jobbip.api.limites import LimiteDebit
from jobbip.api.main import creer_application
from jobbip.bipeur.service import Bipeur
from jobbip.comptes import Comptes
from jobbip.config import Configuration
from jobbip.cv.coffre import Coffre
from jobbip.cv.gemini import LecteurGemini
from jobbip.lecture_cv import CVs, LectureCV
from jobbip.metiers import Metiers
from jobbip.recherche import Recherche
from tests.cv_exemples import CV_CLASSIQUE, pdf
from tests.faux_comptes import (
    FausseVitrine,
    FauxContacts,
    FauxCourrier,
    FauxDepot,
    FauxEnvois,
    FauxProfils,
    FauxSignalements,
    Horloge,
)
from tests.unitaires.test_api_metiers import SITE

PROFIL = {"metier": "vendeuse", "annees": 1, "diplome": "bac", "competences": [], "langues": [], "conseils": []}


class FauxCVs:
    def garder(self, *_: object) -> None: ...

    def lire(self, _: int) -> None:
        return None

    def supprimer(self, _: int) -> bool:
        return False

    def existe(self, _: int) -> bool:
        return False


def client() -> TestClient:
    def gemini(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": json.dumps(PROFIL)}]}}]})

    config = Configuration(_env_file=None, database_url="postgresql://x@localhost/x", url_site=SITE)
    profils = FauxProfils()
    recherche = Recherche(profils, FausseVitrine([]), Horloge())
    lecteur = LecteurGemini("cle", "gemini-test", httpx.Client(transport=httpx.MockTransport(gemini)))
    services = Services(
        Comptes(FauxDepot(), FauxCourrier(), SITE, Horloge()),
        profils,
        recherche,
        FauxContacts(),
        FauxSignalements(),
        Bipeur(FauxEnvois(), recherche, {}),
        lecture_cv=LectureCV(lecteur, Metiers(None)),
        cvs=CVs(FauxCVs(), Coffre(base64.urlsafe_b64encode(os.urandom(32)).decode())),
    )
    application = creer_application(
        config, services, LimiteDebit(1, 600), LimiteDebit(1, 600), limite_cv=LimiteDebit(2, 600)
    )
    return TestClient(application, base_url="https://api.jobbip.example")


def test_la_lecture_a_sa_propre_limite() -> None:
    c = client()
    fichier = pdf(CV_CLASSIQUE)
    statuts = [
        c.post("/cv/lire", content=fichier, headers={"Content-Type": "application/pdf"}).status_code for _ in "abc"
    ]
    assert statuts == [200, 200, 429]
    assert c.post("/metiers/reconnaitre", json={"texte": "vendeuse"}).status_code == 200


def test_garder_un_cv_prend_sur_la_meme_limite() -> None:
    c = client()
    fichier = pdf(CV_CLASSIQUE)
    for _ in "ab":
        c.post("/cv/lire", content=fichier, headers={"Content-Type": "application/pdf"})
    # la limite passe avant la session : un inconnu qui envoie des fichiers est arrêté aussi
    assert c.put("/cv", content=fichier, headers={"Content-Type": "application/pdf"}).status_code == 429

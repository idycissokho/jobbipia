"""GET /activite : le flux du matin montre le dernier passage, ou rien s'il n'y en a pas (ADR 0006)."""

from datetime import UTC, datetime

from fastapi.testclient import TestClient

from jobbip.api.dependances import Services
from jobbip.api.main import creer_application
from jobbip.bipeur.service import Bipeur
from jobbip.comptes import Comptes
from jobbip.config import Configuration
from jobbip.domaine.passages import BilanSite, Passage
from jobbip.domaine.ports import DepotIndisponible
from jobbip.recherche import Recherche
from tests.faux_comptes import (
    FausseVitrine,
    FauxContacts,
    FauxCourrier,
    FauxDepot,
    FauxEnvois,
    FauxProfils,
    FauxSignalements,
)
from tests.unitaires.test_passages import FauxPassages

SITE = "https://jobbip.example"
PASSAGE = Passage(
    debut=datetime(2026, 12, 15, 7, 0, tzinfo=UTC),
    fin=datetime(2026, 12, 15, 7, 6, tzinfo=UTC),
    avec_collecte=True,
    sites=(BilanSite("Liggeybi", 36, 4, 2, 1, 0, 33, False), BilanSite("Expat-Dakar", 92, 0, 1, 0, 0, 91, True)),
    raisons=(("champ manquant : date_limite", 120), ("demande d'argent", 4)),
)


def client(passages: FauxPassages) -> TestClient:
    config = Configuration(_env_file=None, database_url="postgresql://x@localhost/x", url_site=SITE)
    recherche = Recherche(FauxProfils(), FausseVitrine())
    services = Services(
        Comptes(FauxDepot(), FauxCourrier(), SITE),
        FauxProfils(),
        recherche,
        FauxContacts(),
        FauxSignalements(),
        Bipeur(FauxEnvois(), recherche, {}),
        passages,
    )
    return TestClient(
        creer_application(config, services), base_url="https://api.jobbip.example", raise_server_exceptions=False
    )


def test_le_dernier_passage() -> None:
    passages = FauxPassages()
    passages.enregistrer(PASSAGE)
    reponse = client(passages).get("/activite")
    assert reponse.status_code == 200
    assert reponse.json() == {
        "debut": "2026-12-15T07:00:00Z",
        "fin": "2026-12-15T07:06:00Z",
        "avec_collecte": True,
        "sites": [
            {"site": "Liggeybi", "lues": 36, "nouvelles": 4, "pretes": 2, "doublons": 1, "expirees": 0,
             "ecartees": 33, "en_panne": False},
            {"site": "Expat-Dakar", "lues": 92, "nouvelles": 0, "pretes": 1, "doublons": 0, "expirees": 0,
             "ecartees": 91, "en_panne": True},
        ],
        "raisons": [
            {"raison": "champ manquant : date_limite", "nombre": 120},
            {"raison": "demande d'argent", "nombre": 4},
        ],
    }  # fmt: skip


def test_sans_passage_rien_n_est_invente() -> None:
    reponse = client(FauxPassages()).get("/activite")
    assert reponse.status_code == 204
    assert reponse.content == b""


def test_sans_compte_et_sans_cookie() -> None:
    passages = FauxPassages()
    passages.enregistrer(PASSAGE)
    reponse = client(passages).get("/activite")
    assert reponse.status_code == 200
    assert "set-cookie" not in reponse.headers
    assert reponse.headers["cache-control"] == "no-store"


def test_base_en_panne() -> None:
    class EnPanne(FauxPassages):
        def dernier(self) -> Passage | None:
            raise DepotIndisponible("connexion refusée sur 127.0.0.1")

    reponse = client(EnPanne()).get("/activite")
    assert reponse.status_code == 503
    assert "127.0.0.1" not in reponse.text


def test_lecture_seule() -> None:
    for methode in ("POST", "PUT", "DELETE"):
        assert client(FauxPassages()).request(methode, "/activite").status_code == 405

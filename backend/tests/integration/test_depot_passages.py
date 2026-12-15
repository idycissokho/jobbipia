"""Les passages de la chaîne dans PostgreSQL, et GET /activite avec une vraie base."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import Engine, inspect

from jobbip.api.dependances import Services
from jobbip.api.main import creer_application
from jobbip.bipeur.service import Bipeur
from jobbip.comptes import Comptes
from jobbip.config import Configuration
from jobbip.domaine.passages import BilanSite, Passage
from jobbip.persistance.passages import DepotPassagesSQL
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

MATIN = datetime(2026, 12, 15, 7, 0, tzinfo=UTC)


def passage(debut: datetime, avec_collecte: bool = True) -> Passage:
    return Passage(
        debut=debut,
        fin=debut + timedelta(minutes=6),
        avec_collecte=avec_collecte,
        sites=(BilanSite("Liggeybi", 36, 4, 2, 1, 0, 33, False), BilanSite("Expat-Dakar", 0, 0, 0, 0, 0, 0, True)),
        raisons=(("champ manquant : date_limite", 30), ("demande d'argent", 3)),
    )


def test_la_table_existe(base: Engine) -> None:
    assert "passages" in inspect(base).get_table_names()


def test_sans_passage(base: Engine) -> None:
    assert DepotPassagesSQL(base).dernier() is None


def test_le_dernier_passage_est_relu_tel_quel(base: Engine) -> None:
    depot = DepotPassagesSQL(base)
    hier, aujourd_hui = passage(MATIN - timedelta(days=1)), passage(MATIN, avec_collecte=False)
    depot.enregistrer(aujourd_hui)
    depot.enregistrer(hier)  # enregistré après, mais plus ancien
    assert depot.dernier() == aujourd_hui


def test_get_activite_avec_la_vraie_base(base: Engine) -> None:
    DepotPassagesSQL(base).enregistrer(passage(MATIN))
    site = "https://jobbip.example"
    config = Configuration(_env_file=None, database_url="postgresql://x@localhost/x", url_site=site)
    recherche = Recherche(FauxProfils(), FausseVitrine())
    services = Services(
        Comptes(FauxDepot(), FauxCourrier(), site),
        FauxProfils(),
        recherche,
        FauxContacts(),
        FauxSignalements(),
        Bipeur(FauxEnvois(), recherche, {}),
        DepotPassagesSQL(base),
    )
    reponse = TestClient(creer_application(config, services), base_url="https://api.jobbip.example").get("/activite")
    assert reponse.status_code == 200
    corps = reponse.json()
    assert corps["debut"] == "2026-12-15T07:00:00Z"
    assert [s["lues"] for s in corps["sites"]] == [36, 0]
    assert corps["raisons"][1] == {"raison": "demande d'argent", "nombre": 3}

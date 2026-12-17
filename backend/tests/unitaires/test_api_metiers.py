"""POST /metiers/reconnaitre : sans compte, rien n'est gardé ni écrit dans les journaux (F27)."""

import logging

import pytest
from fastapi.testclient import TestClient

from jobbip.api.dependances import Services
from jobbip.api.limites import LimiteDebit
from jobbip.api.main import creer_application
from jobbip.bipeur.service import Bipeur
from jobbip.comptes import Comptes
from jobbip.config import Configuration
from jobbip.metiers import Metiers
from jobbip.recherche import Recherche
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
from tests.unitaires.test_metiers import FauxDictionnaire

SITE = "https://jobbip.example"
ROUTE = "/metiers/reconnaitre"


def client(maximum_metiers: int = 100) -> TestClient:
    config = Configuration(_env_file=None, database_url="postgresql://x@localhost/x", url_site=SITE)
    profils = FauxProfils()
    recherche = Recherche(profils, FausseVitrine([]), Horloge())
    services = Services(
        Comptes(FauxDepot(), FauxCourrier(), SITE, Horloge()),
        profils,
        recherche,
        FauxContacts(),
        FauxSignalements(),
        Bipeur(FauxEnvois(), recherche, {}),
        metiers=Metiers(FauxDictionnaire({"agent de quai": "logistique"})),
    )
    application = creer_application(
        config, services, LimiteDebit(1, 600), LimiteDebit(1, 600), limite_metiers=LimiteDebit(maximum_metiers, 600)
    )
    return TestClient(application, base_url="https://api.jobbip.example", raise_server_exceptions=False)


def test_un_metier_reconnu() -> None:
    reponse = client().post(ROUTE, json={"texte": "Agent de quai"})
    assert reponse.status_code == 200
    assert reponse.json()["metier"] == "logistique"


def test_des_propositions_quand_le_metier_n_est_pas_sur() -> None:
    corps = client().post(ROUTE, json={"texte": "comptabe"}).json()
    assert corps["metier"] is None
    assert corps["propositions"][0] == {"expression": "comptable", "metier": "comptabilite"}


def test_rien_de_trouve() -> None:
    assert client().post(ROUTE, json={"texte": "xqzw"}).json() == {"metier": None, "propositions": []}


@pytest.mark.parametrize("corps", [{"texte": "x" * 81}, {}, {"texte": 3}, {"texte": "comptable", "autre": 1}])
def test_une_demande_mal_formee_est_refusee(corps: dict[str, object]) -> None:
    assert client().post(ROUTE, json=corps).status_code == 422


def test_le_texte_ne_passe_jamais_dans_l_adresse() -> None:
    assert client().get(ROUTE, params={"texte": "comptable"}).status_code == 405


def test_rien_n_est_ecrit_dans_les_journaux(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    client().post(ROUTE, json={"texte": "Moussa Diop comptable"})
    assert "Moussa" not in caplog.text


def test_ni_cookie_ni_cache() -> None:
    reponse = client().post(ROUTE, json={"texte": "comptable"})
    assert "set-cookie" not in reponse.headers
    assert reponse.headers["cache-control"] == "no-store"


def test_une_limite_a_part_qui_ne_touche_pas_l_inscription() -> None:
    c = client(maximum_metiers=2)
    assert [c.post(ROUTE, json={"texte": "comptable"}).status_code for _ in range(3)] == [200, 200, 429]
    # la limite de l'inscription (1) n'a pas été entamée par les métiers
    assert c.post("/inscription", json={}).status_code == 422

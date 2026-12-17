"""POST /recherche : Aïda montre des offres avant toute inscription, sans rien garder (ADR 0006)."""

import logging
import re
from dataclasses import replace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from jobbip.api.dependances import Services
from jobbip.api.limites import LimiteDebit
from jobbip.api.main import creer_application
from jobbip.bipeur.service import Bipeur
from jobbip.comptes import Comptes
from jobbip.config import Configuration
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
    Horloge,
)
from tests.unitaires.test_comparaison import OFFRE

SITE = "https://jobbip.example"
DEMANDE: dict[str, Any] = {"metier": "comptabilite", "ville": "Thiès", "annees_experience": 3}
A_THIES = replace(OFFRE, ville="Thiès")
OFFRES = [
    replace(A_THIES, id=1),
    replace(A_THIES, id=2, annees=None),
    replace(A_THIES, id=3, annees=9),
    replace(A_THIES, id=4, diplome=None, contrat="cdd"),
    replace(A_THIES, id=5, ville="Dakar"),  # autre ville : hors critères
    replace(A_THIES, id=6, metiers=("rh",)),  # autre métier
]


class Appli:
    def __init__(self, maximum: int = 100, maximum_recherche: int = 100) -> None:
        self.depot, self.profils, self.vitrine = FauxDepot(), FauxProfils(), FausseVitrine(list(OFFRES))
        config = Configuration(_env_file=None, database_url="postgresql://x@localhost/x", url_site=SITE)
        recherche = Recherche(self.profils, self.vitrine, Horloge())
        services = Services(
            Comptes(self.depot, FauxCourrier(), SITE, Horloge()),
            self.profils,
            recherche,
            FauxContacts(),
            FauxSignalements(),
            Bipeur(FauxEnvois(), recherche, {}),
        )
        application = creer_application(
            config, services, LimiteDebit(maximum, 600), limite_recherche=LimiteDebit(maximum_recherche, 600)
        )
        self.client = TestClient(application, base_url="https://api.jobbip.example", raise_server_exceptions=False)

    def chercher(self, corps: object = None, **en_tetes: str) -> Any:
        return self.client.post("/recherche", json=DEMANDE if corps is None else corps, headers=en_tetes)


@pytest.fixture
def appli() -> Appli:
    return Appli()


def test_les_trois_meilleures_offres(appli: Appli) -> None:
    reponse = appli.chercher()
    assert reponse.status_code == 200
    corps = reponse.json()
    assert corps["total"] == 4
    assert [o["id"] for o in corps["offres"]] == [1, 4, 2]
    premiere = corps["offres"][0]
    assert premiere["score"] == 100
    assert premiere["lien"] == "https://exemple.sn/1"
    assert premiere["il_manque"] == []
    assert "Diplôme : non précisé" not in premiere["a_verifier"]
    assert "Bac+3 demandé" in premiere["a_verifier"]  # le diplôme n'est pas demandé par Aïda


def test_rien_que_ce_que_montre_get_offres(appli: Appli) -> None:
    offre = appli.chercher().json()["offres"][0]
    assert set(offre) == {
        "id", "titre", "entreprise", "ville", "contrat", "date_limite", "jours_restants",
        "site", "lien", "score", "tu_as", "il_manque", "a_verifier", "nouvelle",
    }  # fmt: skip


def test_les_contrats_sont_ceux_d_un_nouveau_compte(appli: Appli) -> None:
    """Comme à l'inscription : stage et alternance pour qui débute, pas pour une personne expérimentée."""
    appli.vitrine.offres = [replace(A_THIES, id=7, contrat="stage", annees=0)]
    assert appli.chercher({**DEMANDE, "annees_experience": 0}).json()["total"] == 1
    assert appli.chercher({**DEMANDE, "annees_experience": 5}).json()["total"] == 0


def test_tout_le_senegal(appli: Appli) -> None:
    corps = appli.chercher({**DEMANDE, "ville": None}).json()
    assert corps["total"] == 5


def test_aucune_offre(appli: Appli) -> None:
    assert appli.chercher({**DEMANDE, "metier": "informatique"}).json() == {"total": 0, "offres": []}


@pytest.mark.parametrize(
    ("champ", "valeur"),
    [
        ("metier", "astronaute"),
        ("metier", None),
        ("ville", "Paris"),
        ("annees_experience", -1),
        ("annees_experience", 61),
        ("annees_experience", "3"),  # validation stricte : un nombre, pas un texte
        ("annees_experience", 2.5),
        ("annees_experience", True),
    ],
)
def test_demande_refusee(appli: Appli, champ: str, valeur: object) -> None:
    reponse = appli.chercher({**DEMANDE, champ: valeur})
    assert reponse.status_code == 422
    assert list(reponse.json()["erreurs"]) == [champ]
    if isinstance(valeur, str) and len(valeur) > 1:
        assert valeur not in reponse.text  # la valeur reçue n'est jamais recopiée


@pytest.mark.parametrize("oubli", ["metier", "ville", "annees_experience"])
def test_chaque_champ_est_attendu(appli: Appli, oubli: str) -> None:
    corps = {k: v for k, v in DEMANDE.items() if k != oubli}
    assert appli.chercher(corps).status_code == 422


def test_aucun_champ_de_plus(appli: Appli) -> None:
    for corps in ({**DEMANDE, "prenom": "Awa"}, {**DEMANDE, "telephone": "770000000"}, {**DEMANDE, "id": 1}):
        assert appli.chercher(corps).status_code == 422


def test_rien_n_est_enregistre(appli: Appli) -> None:
    appli.chercher()
    assert appli.depot.comptes == {}
    assert appli.profils.comptes == {}


def test_aucun_cookie(appli: Appli) -> None:
    assert "set-cookie" not in appli.chercher().headers
    appli.client.cookies.set("__Host-session", "une-session")
    avec_session = appli.chercher()
    assert "set-cookie" not in avec_session.headers
    assert avec_session.json() == appli.chercher().json()  # la session n'est pas lue


def test_rien_de_la_demande_dans_les_journaux(
    appli: Appli, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    caplog.set_level(logging.DEBUG)
    appli.chercher()
    appli.chercher({**DEMANDE, "ville": "Paris"})
    monkeypatch.setattr(appli.vitrine, "pour_metiers", _panne)
    assert appli.chercher().status_code == 503
    journal = "\n".join(x.getMessage() for x in caplog.records)
    assert not re.search(r"comptabilit|thi[eè]s|paris|testclient", journal, re.I)


def _panne(*_: object) -> None:
    raise DepotIndisponible("connexion refusée sur 127.0.0.1")


def test_limite_par_adresse() -> None:
    appli = Appli(maximum=2, maximum_recherche=2)
    assert [appli.chercher().status_code for _ in range(3)] == [200, 200, 429]
    reponse = appli.chercher()
    assert 0 < int(reponse.headers["retry-after"]) <= 600
    # un compteur à part : chercher ne prend rien sur l'inscription et la connexion
    assert appli.client.post("/connexion/lien", json={"email": "a@exemple.sn"}).status_code == 202


def test_l_inscription_ne_prend_rien_sur_la_recherche() -> None:
    appli = Appli(maximum=1, maximum_recherche=5)
    for _ in range(2):
        appli.client.post("/connexion/lien", json={"email": "a@exemple.sn"})
    assert appli.chercher().status_code == 200


def test_un_autre_site_ne_peut_pas_chercher(appli: Appli) -> None:
    assert appli.chercher(Origin="https://pirate.example").status_code == 403
    reponse = appli.chercher(Origin=SITE)
    assert reponse.status_code == 200
    assert reponse.headers["access-control-allow-origin"] == SITE


def test_un_corps_trop_lourd_est_refuse(appli: Appli) -> None:
    assert appli.chercher({**DEMANDE, "metier": "a" * 20_000}).status_code == 413

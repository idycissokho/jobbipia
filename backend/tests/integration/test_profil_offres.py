"""Profil et offres par l'API, avec une vraie base."""

import re
import time
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from jobbip.api.dependances import Services
from jobbip.api.main import creer_application
from jobbip.bipeur.service import Bipeur
from jobbip.comptes import Comptes
from jobbip.config import Configuration
from jobbip.domaine.offres import OffreVerifiee
from jobbip.persistance.comptes import DepotComptesSQL
from jobbip.persistance.contacts import DepotContactsSQL, DepotEnvoisSQL
from jobbip.persistance.depots import DepotOffresSQL
from jobbip.persistance.profils import DepotProfilsSQL
from jobbip.persistance.relances import DepotRelancesSQL
from jobbip.persistance.signalements import DepotSignalementsSQL
from jobbip.persistance.vitrine import VitrineSQL
from jobbip.recherche import Recherche
from tests.faux_comptes import FauxCanal, FauxCourrier

SITE = "https://jobbip.example"
JOUR = datetime.now(UTC).date()
PROFIL: dict[str, Any] = {
    "prenom": "Awa",
    "metier": "comptabilite",
    "ville": "Dakar",
    "contrats": ["cdi", "cdd"],
    "annees_experience": 3,
    "diplome": "bac+3",
    "seuil": 70,
    "heure_bip": 7,
}


def offre(numero: int, **change: Any) -> OffreVerifiee:
    base = OffreVerifiee(
        lien=f"https://exemple.sn/{numero}",
        source="Liggeybi",
        titre="Comptable",
        entreprise="Exemple",
        ville="Dakar",
        contrat="cdi",
        metiers=("comptabilite",),
        annees=3,
        diplome=3,
        date_limite=JOUR + timedelta(days=10),
        retrait_prevu_le=JOUR + timedelta(days=30),
        texte="Texte complet à ne pas republier",
        cle_doublon=str(numero),
        vue_le=JOUR,
    )
    return replace(base, **change)


class Appli:
    def __init__(self, base: Engine, **en_plus: Any) -> None:
        self.base = base
        self.courrier = FauxCourrier()
        self.whatsapp, self.email = FauxCanal(), FauxCanal()
        profils = DepotProfilsSQL(base)
        services = Services(
            Comptes(DepotComptesSQL(base), self.courrier, SITE),
            profils,
            Recherche(profils, VitrineSQL(base)),
            DepotContactsSQL(base),
            DepotSignalementsSQL(base),
            Bipeur(
                DepotEnvoisSQL(base),
                Recherche(profils, VitrineSQL(base)),
                {"whatsapp": self.whatsapp, "email": self.email},
            ),
            relances=DepotRelancesSQL(base),
            **en_plus,
        )
        config = Configuration(_env_file=None, database_url="postgresql://x@localhost/x", url_site=SITE)
        self.application = creer_application(config, services)

    def publier(self, *offres: OffreVerifiee) -> None:
        DepotOffresSQL(self.base).synchroniser(offres)

    def visiteur(self) -> TestClient:
        return TestClient(self.application, base_url="https://api.jobbip.example")

    def connecter(self, prenom: str = "Awa", **change: Any) -> TestClient:
        client = self.visiteur()
        corps = {
            "prenom": prenom,
            "metier": "comptabilite",
            "email": f"{prenom.lower()}@exemple.sn",
            "annees_experience": 3,
            "diplome": "bac+3",
            "ville": "Dakar",
            "consentement": True,
            **change,
        }
        assert client.post("/inscription", json=corps).status_code == 202
        jeton = re.search(r"jeton=([\w-]+)", self.courrier.envoyes[-1].texte)
        assert jeton
        assert client.post("/connexion", json={"jeton": jeton[1]}).status_code == 204
        return client


@pytest.fixture
def appli(base: Engine) -> Appli:
    return Appli(base)


def lignes(base: Engine, table: str) -> int:
    with base.connect() as c:
        return int(c.scalar(text(f"SELECT count(*) FROM {table}")) or 0)


@pytest.mark.parametrize(
    ("methode", "chemin"),
    [("GET", "/profil"), ("PUT", "/profil"), ("DELETE", "/profil"), ("GET", "/offres"), ("GET", "/offres/1")],
)
def test_sans_connexion_rien_n_est_visible(appli: Appli, methode: str, chemin: str) -> None:
    corps = PROFIL if methode == "PUT" else None
    assert appli.visiteur().request(methode, chemin, json=corps).status_code == 401


def test_voir_son_profil(appli: Appli) -> None:
    attendu = {**PROFIL, "email": "awa@exemple.sn", "contrats": ["cdi", "cdd", "freelance", "interim"], "cv": False}
    assert appli.connecter().get("/profil").json() == attendu


def test_modifier_son_profil(appli: Appli) -> None:
    awa = appli.connecter()
    nouveau = {
        **PROFIL,
        "prenom": "Aminata",
        "metier": "rh",
        "ville": None,
        "diplome": None,
        "contrats": ["stage", "cdi", "stage"],
        "seuil": 85,
        "heure_bip": 18,
    }
    reponse = awa.put("/profil", json=nouveau)
    assert reponse.status_code == 200
    assert reponse.json() == {**nouveau, "email": "awa@exemple.sn", "contrats": ["stage", "cdi"], "cv": False}
    assert awa.get("/profil").json() == reponse.json()


@pytest.mark.parametrize(
    ("champ", "valeur"),
    [
        ("seuil", 69),
        ("seuil", 101),
        ("heure_bip", 9),
        ("heure_bip", None),
        ("contrats", []),
        ("contrats", ["esclavage"]),
        ("metier", "astronaute"),
        ("prenom", ""),
        ("email", "autre@exemple.sn"),
        ("id", 2),
    ],
)
def test_modification_refusee(appli: Appli, champ: str, valeur: object) -> None:
    awa = appli.connecter()
    avant = awa.get("/profil").json()
    reponse = awa.put("/profil", json={**PROFIL, champ: valeur})
    assert reponse.status_code == 422
    assert list(reponse.json()["erreurs"]) == [champ]
    assert awa.get("/profil").json() == avant


def test_un_champ_oublie_n_efface_rien(appli: Appli) -> None:
    sans_ville = {k: v for k, v in PROFIL.items() if k != "ville"}
    assert appli.connecter().put("/profil", json=sans_ville).status_code == 422


def test_chacun_ne_touche_que_son_profil(appli: Appli) -> None:
    awa, moussa = appli.connecter("Awa"), appli.connecter("Moussa")
    avant = moussa.get("/profil").json()
    assert awa.put("/profil", json={**PROFIL, "prenom": "Aminata"}).json()["email"] == "awa@exemple.sn"
    for methode in ("GET", "PUT", "DELETE"):  # le profil d'un autre n'a pas d'adresse
        assert awa.request(methode, "/profil/2", json=PROFIL if methode == "PUT" else None).status_code == 404
    assert moussa.get("/profil").json() == avant
    assert awa.delete("/profil").status_code == 204
    assert moussa.get("/profil").json() == avant


def test_tout_supprimer_efface_vraiment(appli: Appli) -> None:
    awa = appli.connecter()
    appli.publier(offre(1))
    with appli.base.begin() as c:
        c.execute(
            text(
                "INSERT INTO envois (utilisateur_id, offre_id, jour, canal, score) "
                "SELECT u.id, o.id, '2026-12-11', 'email', 80 FROM utilisateurs u, offres o"
            )
        )
    cookies = dict(awa.cookies)
    reponse = awa.delete("/profil")
    assert (reponse.status_code, dict(awa.cookies)) == (204, {})
    tables = ("utilisateurs", "profils", "sessions", "liens_connexion", "envois")
    assert [lignes(appli.base, t) for t in tables] == [0] * 5
    assert lignes(appli.base, "offres") == 1
    awa.cookies.update(cookies)
    assert awa.get("/profil").status_code == 401


def test_les_offres_avec_leur_score(appli: Appli) -> None:
    appli.publier(
        offre(1, annees=9, diplome=None),
        offre(2),
        offre(3, metiers=("transport",), titre="Chauffeur"),
        offre(4, ville="Thiès"),
        offre(5, contrat="stage"),
    )
    reponse = appli.connecter().get("/offres")
    corps = reponse.json()
    assert corps["total"] == 2
    meilleure, autre = corps["offres"]
    assert meilleure == {
        "id": meilleure["id"],
        "titre": "Comptable",
        "entreprise": "Exemple",
        "ville": "Dakar",
        "contrat": "cdi",
        "date_limite": str(JOUR + timedelta(days=10)),
        "jours_restants": 10,
        "site": "Liggeybi",
        "lien": "https://exemple.sn/2",
        "score": 100,
        "tu_as": ["Ton métier", "Dakar", "CDI", "3 ans d'expérience", "Bac+3"],
        "il_manque": [],
        "a_verifier": [],
        "nouvelle": True,  # lue aujourd'hui
    }
    assert autre["score"] < 70
    assert autre["il_manque"] == ["9 ans d'expérience demandés"]
    assert autre["a_verifier"] == ["Diplôme : non précisé"]
    assert "republier" not in reponse.text


def test_la_date_du_site_cache_l_offre_mais_n_est_jamais_montree(appli: Appli) -> None:
    demain = JOUR + timedelta(days=1)
    appli.publier(
        offre(1, date_limite=None, retrait_prevu_le=demain),
        offre(2, date_limite=None, retrait_prevu_le=JOUR - timedelta(days=1)),
        offre(3, date_limite=JOUR - timedelta(days=1)),
        offre(4, date_limite=JOUR, retrait_prevu_le=None),
    )
    awa = appli.connecter()
    reponse = awa.get("/offres")
    vues = {o["lien"][-1]: (o["date_limite"], o["jours_restants"]) for o in reponse.json()["offres"]}
    assert vues == {"1": (None, None), "4": (str(JOUR), 0)}
    assert str(demain) not in reponse.text
    statuts = [awa.get(f"/offres/{i}").status_code for i in identifiants(appli.base)]
    assert statuts == [200, 404, 404, 200]


def identifiants(base: Engine) -> list[int]:
    with base.connect() as c:
        return list(c.scalars(text("SELECT id FROM offres ORDER BY lien")))


def test_filtres_et_pages(appli: Appli) -> None:
    appli.publier(*(offre(i) for i in range(1, 4)), offre(4, contrat="cdd", annees=9))
    awa = appli.connecter()
    assert awa.get("/offres", params={"contrat": "cdd"}).json()["total"] == 1
    assert awa.get("/offres", params={"score_min": 70}).json()["total"] == 3
    pages = [awa.get("/offres", params={"nombre": 2, "debut": d}).json() for d in (0, 2)]
    assert [len(p["offres"]) for p in pages] == [2, 2]
    assert len({o["id"] for p in pages for o in p["offres"]}) == 4


@pytest.mark.parametrize(
    "filtre", [{"nombre": 51}, {"nombre": 0}, {"debut": -1}, {"score_min": 101}, {"contrat": "x"}, {"inconnu": 1}]
)
def test_filtre_refuse(appli: Appli, filtre: dict[str, Any]) -> None:
    reponse = appli.connecter().get("/offres", params=filtre)
    assert (reponse.status_code, list(reponse.json()["erreurs"])) == (422, list(filtre))


def test_une_seule_offre(appli: Appli) -> None:
    appli.publier(offre(1), offre(2, contrat="stage"))
    awa = appli.connecter()
    premiere, stage = (awa.get(f"/offres/{i}").json() for i in identifiants(appli.base))
    assert premiere == awa.get("/offres").json()["offres"][0]
    assert (stage["score"], stage["tu_as"]) == (None, [])  # hors de ses critères
    appli.publier(offre(2))
    assert awa.get(f"/offres/{premiere['id']}").status_code == 404
    for inconnu in (0, -1, 10**20, -(10**20)):
        assert awa.get(f"/offres/{inconnu}").status_code == 404


def test_la_liste_est_rapide_avec_1000_offres(appli: Appli) -> None:
    """La médiane, et non le p95 : la mesure de couverture et une machine chargée faussent les pires temps."""
    longue = "Vous avez au moins 3 ans d'expérience en comptabilité.\n" * 60
    appli.publier(*(offre(i, titre=f"Comptable {i}", texte=longue) for i in range(1000)))
    awa = appli.connecter()
    durees = []
    for _ in range(20):
        debut = time.perf_counter()
        assert awa.get("/offres").json()["total"] == 1000
        durees.append(time.perf_counter() - debut)
    assert sorted(durees)[10] < 0.3

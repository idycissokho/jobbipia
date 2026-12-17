"""F28 : Ma mission et « Relancer Aïda », une fois par jour, sans jamais relire un site."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import Engine, text

from jobbip.collecte import http
from jobbip.persistance.relances import DepotRelancesSQL
from tests.integration.test_profil_offres import JOUR, PROFIL, Appli, lignes, offre

DEJA = "Tu as déjà relancé Aïda aujourd’hui. Reviens demain."


@pytest.fixture
def appli(base: Engine) -> Appli:
    a = Appli(base)
    a.publier(
        offre(1),
        offre(2, titre="Aide comptable", vue_le=JOUR - timedelta(days=3)),
        offre(3, titre="Chargée RH", metiers=("rh",)),
    )
    return a


@pytest.mark.parametrize(("methode", "chemin"), [("GET", "/ma-mission"), ("POST", "/relance")])
def test_sans_connexion_rien(appli: Appli, methode: str, chemin: str) -> None:
    assert appli.visiteur().request(methode, chemin).status_code == 401


def test_le_tableau_du_jour(appli: Appli) -> None:
    tableau = appli.connecter().get("/ma-mission").json()
    assert {k: tableau[k] for k in ("prenom", "metier", "ville", "contrats", "seuil", "heure_bip")} == {
        "prenom": "Awa",
        "metier": "comptabilite",
        "ville": "Dakar",
        "contrats": ["cdi", "cdd", "freelance", "interim"],
        "seuil": 70,
        "heure_bip": 7,
    }
    assert [(o["id"], o["nouvelle"]) for o in tableau["offres"]] == [(1, True), (2, False)]
    assert (tableau["pour_toi"], tableau["nouvelles"], tableau["relance_possible"]) == (2, 1, True)
    assert "texte" not in tableau["offres"][0]


def test_une_seule_relance_par_jour(appli: Appli) -> None:
    awa = appli.connecter()
    premiere = awa.post("/relance")
    assert premiere.status_code == 200
    assert [o["id"] for o in premiere.json()["offres"]] == [1, 2]
    assert premiere.json()["relance_possible"] is False
    deuxieme = awa.post("/relance")
    assert deuxieme.status_code == 429
    assert deuxieme.json() == {"message": DEJA}
    assert 0 < int(deuxieme.headers["Retry-After"]) <= 24 * 3600
    assert awa.get("/ma-mission").json()["relance_possible"] is False
    assert lignes(appli.base, "relances") == 1


def test_double_clic_et_deux_onglets_une_seule_relance(appli: Appli) -> None:
    awa = appli.connecter()
    onglets = [awa]
    for _ in range(5):
        onglet = appli.visiteur()
        onglet.cookies.update(awa.cookies)
        onglets.append(onglet)
    with ThreadPoolExecutor(len(onglets)) as groupe:
        statuts = sorted(groupe.map(lambda c: c.post("/relance").status_code, onglets))
    assert statuts == [200] + [429] * 5
    assert lignes(appli.base, "relances") == 1


def test_la_relance_ne_lit_aucun_site(appli: Appli, monkeypatch: pytest.MonkeyPatch) -> None:
    def interdit(*_: object, **__: object) -> None:
        raise AssertionError("la relance a voulu lire un site")

    monkeypatch.setattr(http.ClientPoli, "__init__", interdit)
    assert appli.connecter().post("/relance").status_code == 200


def test_la_relance_refait_le_tri_avec_la_mission_modifiee(appli: Appli) -> None:
    awa = appli.connecter()
    assert awa.put("/profil", json={**PROFIL, "metier": "rh"}).status_code == 200
    assert [o["id"] for o in awa.post("/relance").json()["offres"]] == [3]


def test_chacun_sa_relance(appli: Appli) -> None:
    assert appli.connecter("Awa").post("/relance").status_code == 200
    assert appli.connecter("Moussa").post("/relance").status_code == 200


def test_le_depot_une_relance_par_personne_et_par_jour(appli: Appli) -> None:
    awa = appli.connecter()
    with appli.base.connect() as c:
        qui = int(c.scalar(text("SELECT id FROM utilisateurs")) or 0)
    depot, maintenant = DepotRelancesSQL(appli.base), datetime.now(UTC)
    assert not depot.faite(qui, JOUR)
    assert depot.noter(qui, JOUR, maintenant)
    assert not depot.noter(qui, JOUR, maintenant)
    assert depot.faite(qui, JOUR)
    assert depot.noter(qui, JOUR + timedelta(days=1), maintenant)
    assert awa.delete("/profil").status_code == 204
    assert lignes(appli.base, "relances") == 0

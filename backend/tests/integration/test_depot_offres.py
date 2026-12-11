"""Le dépôt des offres : ajoute, met à jour, désactive, sans doublon."""

from dataclasses import replace
from datetime import date

import pytest
from sqlalchemy import Engine, text

from jobbip.domaine.offres import Bilan, OffreVerifiee
from jobbip.persistance.depots import DepotOffresSQL

OFFRE = OffreVerifiee(
    lien="https://exemple.sn/1",
    source="Liggeybi",
    titre="Chauffeur",
    entreprise="Exemple",
    ville="Dakar",
    contrat="cdd",
    metiers=("transport",),
    annees=3,
    diplome=None,
    date_limite=None,
    retrait_prevu_le=date(2027, 1, 9),
    texte="Texte de l'annonce",
    cle_doublon="chauffeu|exemple|dakar",
    vue_le=date(2026, 12, 10),
)
AUTRE = replace(OFFRE, lien="https://exemple.sn/2", date_limite=date(2026, 12, 23), metiers=("transport", "securite"))


def test_une_offre_relue_est_identique(base: Engine) -> None:
    depot = DepotOffresSQL(base)
    assert depot.synchroniser([OFFRE, AUTRE]) == Bilan(ajoutees=2, modifiees=0, desactivees=0)
    assert sorted(depot.actives(), key=lambda o: o.lien) == [OFFRE, AUTRE]


def test_relancer_ne_change_rien(base: Engine) -> None:
    depot = DepotOffresSQL(base)
    depot.synchroniser([OFFRE])
    with base.connect() as c:
        avant = c.execute(text("SELECT * FROM offres")).all()
    assert depot.synchroniser([OFFRE]) == Bilan(0, 0, 0)
    with base.connect() as c:
        assert c.execute(text("SELECT * FROM offres")).all() == avant


def test_une_offre_changee_est_mise_a_jour(base: Engine) -> None:
    depot = DepotOffresSQL(base)
    depot.synchroniser([OFFRE])
    nouvelle = replace(OFFRE, date_limite=date(2026, 12, 20))
    assert depot.synchroniser([nouvelle]) == Bilan(0, 1, 0)
    assert depot.actives() == [nouvelle]


def test_une_offre_qui_n_est_plus_prete_est_desactivee_pas_supprimee(base: Engine) -> None:
    depot = DepotOffresSQL(base)
    depot.synchroniser([OFFRE, AUTRE])
    assert depot.synchroniser([AUTRE]) == Bilan(0, 0, 1)
    assert depot.actives() == [AUTRE]
    with base.connect() as c:
        assert c.scalar(text("SELECT count(*) FROM offres")) == 2
    assert depot.synchroniser([OFFRE, AUTRE]) == Bilan(0, 1, 0)  # elle revient
    assert depot.synchroniser([]) == Bilan(0, 0, 2)


def test_tout_ou_rien(base: Engine) -> None:
    depot = DepotOffresSQL(base)
    depot.synchroniser([OFFRE])
    with pytest.raises(Exception, match="contrat"):
        depot.synchroniser([AUTRE, replace(OFFRE, contrat=None)])  # type: ignore[arg-type]
    assert depot.actives() == [OFFRE]


def test_un_texte_hostile_reste_du_texte(base: Engine) -> None:
    depot = DepotOffresSQL(base)
    piege = replace(OFFRE, texte="'); DROP TABLE offres; --\x00 fin", titre="Chauffeur\x00")
    depot.synchroniser([piege])
    assert depot.actives() == [replace(piege, texte="'); DROP TABLE offres; -- fin", titre="Chauffeur")]


def test_beaucoup_d_offres_d_un_coup(base: Engine) -> None:
    depot = DepotOffresSQL(base)
    offres = [replace(OFFRE, lien=f"https://exemple.sn/{n}") for n in range(2500)]
    assert depot.synchroniser(offres) == Bilan(2500, 0, 0)
    assert depot.synchroniser(offres) == Bilan(0, 0, 0)

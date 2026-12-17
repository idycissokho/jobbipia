"""F28 : le tableau de Ma mission et l'ordre de la relance, sans base."""

from datetime import UTC, date, datetime, timedelta

import pytest

from jobbip.domaine.comparaison import Comparaison
from jobbip.domaine.comptes import Criteres
from jobbip.domaine.offres import OffreActive
from jobbip.ma_mission import MaMission
from jobbip.recherche import OffreTrouvee

MAINTENANT = datetime(2026, 12, 17, 9, 0, tzinfo=UTC)
JOUR = MAINTENANT.date()
CRITERES = Criteres("Awa", ("comptabilite",), "Dakar", ("cdi",), 1, None, 70)


def trouvee(id_: int, score: int, vue_le: date) -> OffreTrouvee:
    offre = OffreActive(
        id_, "https://x.sn", "Liggeybi", "Comptable", "Ex", "Dakar", "cdi", ("comptabilite",), None, None, None, vue_le
    )
    return OffreTrouvee(offre, Comparaison(score, (), (), ()))


class FausseRecherche:
    def __init__(self, offres: list[OffreTrouvee], panne: bool = False) -> None:
        self.offres, self.panne = offres, panne

    def maintenant(self) -> datetime:
        return MAINTENANT

    def aujourd_hui(self) -> date:
        return JOUR

    def toutes(self, _: int) -> tuple[Criteres, list[OffreTrouvee]] | None:
        if self.panne:
            raise RuntimeError("base en panne")
        return CRITERES, self.offres


class FaussesRelances:
    def __init__(self) -> None:
        self.notees: set[tuple[int, date]] = set()

    def noter(self, utilisateur: int, jour: date, _: datetime) -> bool:
        if (utilisateur, jour) in self.notees:
            return False
        self.notees.add((utilisateur, jour))
        return True

    def faite(self, utilisateur: int, jour: date) -> bool:
        return (utilisateur, jour) in self.notees


def mission(recherche: FausseRecherche, relances: FaussesRelances) -> MaMission:
    return MaMission(recherche, relances)  # type: ignore[arg-type]  # faux duck-typés


def test_nouvelles_ne_compte_que_les_offres_pour_toi_lues_aujourdhui() -> None:
    offres = [trouvee(1, 85, JOUR - timedelta(days=2)), trouvee(2, 80, JOUR), trouvee(3, 40, JOUR)]
    tableau = mission(FausseRecherche(offres), FaussesRelances()).tableau(1)
    assert tableau is not None
    assert (tableau.pour_toi, tableau.nouvelles) == (2, 1)


def test_une_relance_qui_echoue_ne_compte_pas() -> None:
    relances = FaussesRelances()
    with pytest.raises(RuntimeError):
        mission(FausseRecherche([], panne=True), relances).relancer(1)
    assert relances.notees == set()
    assert mission(FausseRecherche([]), relances).relancer(1) is not None


def test_sans_profil_la_relance_nest_pas_notee() -> None:
    class SansProfil(FausseRecherche):
        def toutes(self, _: int) -> None:
            return None

    relances = FaussesRelances()
    assert mission(SansProfil([]), relances).relancer(1) is None
    assert relances.notees == set()


def test_apres_la_relance_elle_nest_plus_possible() -> None:
    tableau = mission(FausseRecherche([]), FaussesRelances()).relancer(1)
    assert tableau is not None and tableau.relance_possible is False

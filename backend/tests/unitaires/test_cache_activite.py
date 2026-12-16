"""GET /activite lit la base au plus une fois par minute : les chiffres ne changent qu'une fois par jour."""

import pytest

from jobbip.api.cache import DernierPassage
from jobbip.domaine.passages import Passage
from jobbip.domaine.ports import DepotIndisponible
from tests.unitaires.test_api_activite import PASSAGE, client
from tests.unitaires.test_passages import FauxPassages


class Compteur(FauxPassages):
    def __init__(self) -> None:
        super().__init__()
        self.lectures = 0
        self.panne = False

    def dernier(self) -> Passage | None:
        self.lectures += 1
        if self.panne:
            raise DepotIndisponible("connexion refusée")
        return super().dernier()


class Horloge:
    def __init__(self) -> None:
        self.t = 1000.0

    def __call__(self) -> float:
        return self.t


def test_une_seule_lecture_par_minute() -> None:
    depot, horloge = Compteur(), Horloge()
    depot.enregistrer(PASSAGE)
    cache = DernierPassage(60, horloge)
    assert [cache.dernier(depot) for _ in range(5)] == [PASSAGE] * 5
    assert depot.lectures == 1
    horloge.t += 59
    cache.dernier(depot)
    assert depot.lectures == 1
    horloge.t += 1
    cache.dernier(depot)
    assert depot.lectures == 2


def test_un_nouveau_passage_se_voit_apres_une_minute() -> None:
    depot, horloge = Compteur(), Horloge()
    cache = DernierPassage(60, horloge)
    assert cache.dernier(depot) is None
    depot.enregistrer(PASSAGE)
    assert cache.dernier(depot) is None  # encore en cache
    horloge.t += 60
    assert cache.dernier(depot) == PASSAGE


def test_une_panne_n_est_jamais_gardee() -> None:
    depot, horloge = Compteur(), Horloge()
    depot.enregistrer(PASSAGE)
    cache = DernierPassage(60, horloge)
    depot.panne = True
    with pytest.raises(DepotIndisponible):
        cache.dernier(depot)
    depot.panne = False
    assert cache.dernier(depot) == PASSAGE  # relu tout de suite, sans attendre la minute
    assert depot.lectures == 2


def test_la_route_passe_par_le_cache() -> None:
    depot = Compteur()
    depot.enregistrer(PASSAGE)
    api = client(depot)
    assert [api.get("/activite").status_code for _ in range(10)] == [200] * 10
    assert depot.lectures == 1

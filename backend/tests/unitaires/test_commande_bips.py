"""python -m jobbip.bipeur : les bips de l'heure, sans relire un site (F28)."""

from typing import cast

import pytest

from jobbip.bipeur import __main__ as commande
from jobbip.bipeur.service import Bipeur
from jobbip.collecte import http
from jobbip.domaine.ports import DepotIndisponible
from tests.unitaires.test_pipeline_base import FauxBipeur


@pytest.mark.parametrize(("echecs", "code"), [(0, 0), (2, 1)])
def test_les_bips_partent_sans_collecte(monkeypatch: pytest.MonkeyPatch, echecs: int, code: int) -> None:
    def interdit(*_: object, **__: object) -> None:
        raise AssertionError("aucun site ne doit être lu")

    monkeypatch.setattr(http.ClientPoli, "__init__", interdit)
    bipeur = FauxBipeur(echecs)
    assert commande.main(lambda: cast(Bipeur, bipeur)) == code
    assert bipeur.passages == 1


def test_base_en_panne(caplog: pytest.LogCaptureFixture) -> None:
    def ouvrir() -> Bipeur:
        raise DepotIndisponible("DATABASE_URL : absente")

    assert commande.main(ouvrir) == 1
    assert "DATABASE_URL" in caplog.text

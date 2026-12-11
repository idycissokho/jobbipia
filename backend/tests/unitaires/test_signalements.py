"""La commande qui aide Idy à vérifier les offres signalées."""

import pytest

from jobbip import signalements
from jobbip.domaine.offres import OffreSignalee
from jobbip.domaine.ports import DepotIndisponible, DepotSignalements
from tests.faux_comptes import FauxSignalements


def test_lister_puis_blanchir(capsys: pytest.CaptureFixture[str]) -> None:
    depot = FauxSignalements([OffreSignalee(12, "Comptable", "Exemple", "https://exemple.sn/12", 4)])
    assert signalements.main([], lambda: depot) == 0
    assert "4 × offre 12 : Comptable, Exemple" in capsys.readouterr().out
    assert signalements.main(["blanchir", "12"], lambda: depot) == 0
    assert "1 signalement(s)" in capsys.readouterr().out
    assert depot.offres == []


def test_base_en_panne() -> None:
    def ouvrir() -> DepotSignalements:
        raise DepotIndisponible("DATABASE_URL : absente")

    assert signalements.main([], ouvrir) == 1

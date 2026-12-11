"""Le pipeline et la commande utilisent le dictionnaire complété par la base."""

import csv
import logging
from collections.abc import Mapping, Sequence
from datetime import date
from functools import partial
from pathlib import Path

import pytest

from jobbip import collecte, expressions, pipeline
from jobbip.domaine.expressions import ExpressionRefusee
from jobbip.domaine.offres import Bilan, OffreVerifiee
from jobbip.domaine.ports import DepotIndisponible

JOUR = date(2026, 12, 10)
ANNONCE = {
    "site": "Bon",
    "titre": "Agent de quai",
    "entreprise": "Exemple",
    "ville": "Dakar",
    "limite": "2026-12-23",
    "type": "CDD",
    "lien": "https://exemple.sn/1",
    "texte": "",
    "lue_le": "2026-12-10",
}


class FauxDictionnaire:
    def __init__(self) -> None:
        self.ajouts: dict[str, str] = {}

    def completer(self, code: Mapping[str, str]) -> dict[str, str]:
        return {**code, **self.ajouts}

    def ajouter(self, expression: str, metier: str) -> None:
        if expression in self.ajouts:
            raise ExpressionRefusee("déjà dans le dictionnaire")
        self.ajouts[expression] = metier


class FauxDepot:
    def __init__(self) -> None:
        self.recues: list[OffreVerifiee] = []

    def synchroniser(self, offres: Sequence[OffreVerifiee]) -> Bilan:
        self.recues = list(offres)
        return Bilan(len(offres), 0, 0)


def en_panne() -> FauxDictionnaire:
    raise DepotIndisponible("connexion refusée")


@pytest.fixture
def fichier(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    fichier = tmp_path / "offres.json"
    monkeypatch.setattr(collecte, "SITES", {"Bon": ()})
    collecte.enregistrer([ANNONCE, {**ANNONCE, "titre": "Chauffeur", "lien": "https://exemple.sn/2"}], fichier)
    monkeypatch.setattr(pipeline, "executer", partial(pipeline.executer, fichier=fichier))
    monkeypatch.setattr(pipeline, "mettre_en_base", partial(pipeline.mettre_en_base, fichier=fichier))
    return fichier


def titres_du_csv(fichier: Path) -> list[str]:
    with fichier.with_suffix(".csv").open(encoding="utf-8-sig") as f:
        return [x["titre"] for x in csv.DictReader(f, delimiter=";")]


def test_une_expression_ajoutee_est_reconnue_au_passage_suivant(fichier: Path) -> None:
    dictionnaire, depot = FauxDictionnaire(), FauxDepot()
    assert pipeline.main(["--sans-collecte"], lambda: depot, lambda: dictionnaire) == 0
    assert titres_du_csv(fichier) == ["Chauffeur"]
    assert expressions.main(["ajouter", "Agent de quai", "logistique"], lambda: dictionnaire) == 0
    assert pipeline.main(["--sans-collecte"], lambda: depot, lambda: dictionnaire) == 0
    assert titres_du_csv(fichier) == ["Agent de quai", "Chauffeur"]
    assert {o.titre: o.metiers for o in depot.recues} == {"Agent de quai": ("logistique",), "Chauffeur": ("transport",)}


def test_dictionnaire_en_panne_le_csv_est_fait_mais_la_base_ne_change_pas(
    fichier: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """Avec un dictionnaire incomplet, des offres valables seraient désactivées à tort."""

    def interdit() -> FauxDepot:
        raise AssertionError("la base ne doit pas être modifiée")

    with caplog.at_level(logging.INFO):
        assert pipeline.main(["--sans-collecte"], interdit, en_panne) == 1
    assert titres_du_csv(fichier) == ["Chauffeur"]
    assert "Dictionnaire" in caplog.text


@pytest.mark.parametrize(
    ("expression", "metier", "message"),
    [("agent de quai", "astronaute", "métier inconnu"), ("chauffeur", "transport", "déjà")],
)
def test_la_commande_explique_un_refus(
    expression: str, metier: str, message: str, capsys: pytest.CaptureFixture[str]
) -> None:
    dictionnaire = FauxDictionnaire()
    assert expressions.main(["ajouter", expression, metier], lambda: dictionnaire) == 1
    assert message in capsys.readouterr().out
    assert dictionnaire.ajouts == {}


def test_la_commande_signale_une_base_en_panne(capsys: pytest.CaptureFixture[str]) -> None:
    assert expressions.main(["ajouter", "agent de quai", "logistique"], en_panne) == 1
    assert "connexion refusée" in capsys.readouterr().out

"""Le dictionnaire de métiers peut être complété sans changer le résultat par défaut."""

import re

import pytest

from jobbip.domaine.expressions import ExpressionRefusee, preparer
from jobbip.matching import EXPRESSIONS, Lexique, metiers


def test_sans_dictionnaire_rien_ne_change() -> None:
    assert metiers("Chauffeur livreur et vendeur") == ["transport", "commercial"]
    assert metiers("Agent de quai") == []


def test_une_expression_ajoutee_est_reconnue() -> None:
    lexique = Lexique({**EXPRESSIONS, "agent de quai": "logistique"})
    assert metiers("Agents de quai (H/F)", lexique) == []  # le pluriel ne porte que sur la fin
    assert metiers("Agent de quais", lexique) == ["logistique"]
    assert metiers("Chauffeur", lexique) == ["transport"]
    assert metiers("Agent de quai") == []  # le dictionnaire par défaut n'a pas bougé


def test_la_plus_longue_expression_gagne() -> None:
    lexique = Lexique({"agent": "administratif", "agent de quai": "logistique"})
    assert metiers("Agent de quai", lexique) == ["logistique"]


def test_un_dictionnaire_vide_ne_reconnait_rien() -> None:
    assert metiers("Chauffeur", Lexique({})) == []


def test_les_expressions_sont_preparees_une_seule_fois(monkeypatch: pytest.MonkeyPatch) -> None:
    lexique = Lexique({"chauffeur": "transport"})

    def interdit(*_: object) -> None:
        raise AssertionError("expression préparée à chaque titre")

    monkeypatch.setattr(re, "compile", interdit)
    assert metiers("Chauffeur", lexique) == ["transport"]


def test_une_expression_est_normalisee() -> None:
    assert preparer("  Agent de  QUAI ", "logistique") == "agent de quai"


@pytest.mark.parametrize(
    ("expression", "metier", "raison"),
    [
        ("agent de quai", "astronaute", "métier inconnu"),
        ("chauffeur", "transport", "déjà"),
        ("Chauffeur", "logistique", "déjà"),
        (" ?! ", "logistique", "trop courte"),
        ("a", "logistique", "trop courte"),
    ],
)
def test_expression_refusee(expression: str, metier: str, raison: str) -> None:
    with pytest.raises(ExpressionRefusee, match=raison):
        preparer(expression, metier)

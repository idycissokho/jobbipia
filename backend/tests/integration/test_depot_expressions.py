"""Le dictionnaire en base suit le code, sans jamais effacer les ajouts d'Idy."""

import csv
from pathlib import Path

import pytest
from sqlalchemy import Engine, text

from jobbip.domaine.expressions import ExpressionRefusee
from jobbip.matching import EXPRESSIONS, Lexique, metiers
from jobbip.persistance.depots import DepotExpressionsSQL

ANNONCES = Path(__file__).parents[1] / "annonces.csv"


def lignes(base: Engine) -> list[tuple[object, ...]]:
    with base.connect() as c:
        requete = "SELECT expression, metier, origine, validee FROM expressions ORDER BY expression"
        return [tuple(x) for x in c.execute(text(requete))]


def ajouter_groq(base: Engine, expression: str, metier: str) -> None:
    with base.begin() as c:
        c.execute(
            text("INSERT INTO expressions (expression, metier, origine) VALUES (:e, :m, 'groq')"),
            {"e": expression, "m": metier},
        )


def test_le_dictionnaire_de_la_base_donne_le_meme_resultat_que_le_code(base: Engine) -> None:
    depot = DepotExpressionsSQL(base)
    assert depot.completer(EXPRESSIONS) == EXPRESSIONS
    assert list(depot.completer(EXPRESSIONS)) == list(EXPRESSIONS)  # même ordre : même métier principal
    assert len(lignes(base)) == len(EXPRESSIONS)
    lexique = Lexique(depot.completer(EXPRESSIONS))
    with ANNONCES.open(encoding="utf-8") as f:
        titres = [a["titre"] for a in csv.DictReader(f, delimiter=";")]
    assert titres and [metiers(t, lexique) for t in titres] == [metiers(t) for t in titres]


def test_relancer_ne_change_rien(base: Engine) -> None:
    depot = DepotExpressionsSQL(base)
    depot.completer(EXPRESSIONS)
    avant = lignes(base)
    depot.completer(EXPRESSIONS)
    assert lignes(base) == avant


def test_la_base_suit_le_code_et_garde_les_ajouts(base: Engine) -> None:
    depot = DepotExpressionsSQL(base)
    depot.completer({"chauffeur": "transport", "commis": "restauration", "data": "informatique"})
    depot.ajouter("agent de quai", "logistique")
    apres = depot.completer({"chauffeur": "transport", "commis": "commercial"})
    assert apres == {"chauffeur": "transport", "commis": "commercial", "agent de quai": "logistique"}
    assert lignes(base) == [
        ("agent de quai", "logistique", "manuel", True),
        ("chauffeur", "transport", "code", True),
        ("commis", "commercial", "code", True),
    ]


def test_le_choix_d_idy_passe_avant_le_code(base: Engine) -> None:
    depot = DepotExpressionsSQL(base)
    depot.ajouter("agent de quai", "logistique")
    assert depot.completer({"agent de quai": "transport"}) == {"agent de quai": "logistique"}


def test_une_expression_de_groq_attend_une_validation(base: Engine) -> None:
    depot = DepotExpressionsSQL(base)
    ajouter_groq(base, "agent de quai", "transport")
    assert depot.completer({}) == {}
    depot.ajouter("agent de quai", "logistique")  # Idy la valide, avec le bon métier
    assert depot.completer({}) == {"agent de quai": "logistique"}
    assert lignes(base) == [("agent de quai", "logistique", "manuel", True)]


def test_une_expression_deja_ajoutee_est_refusee(base: Engine) -> None:
    depot = DepotExpressionsSQL(base)
    depot.ajouter("agent de quai", "logistique")
    with pytest.raises(ExpressionRefusee, match="déjà"):
        depot.ajouter("agent de quai", "transport")
    assert lignes(base) == [("agent de quai", "logistique", "manuel", True)]


def test_l_api_lit_les_ajouts_valides_sans_rien_modifier(base: Engine) -> None:
    depot = DepotExpressionsSQL(base)
    depot.completer(EXPRESSIONS)
    depot.ajouter("agent de quai", "logistique")
    ajouter_groq(base, "aide magasinier", "logistique")  # pas encore validée par Idy
    avant = lignes(base)
    assert depot.validees() == {"agent de quai": "logistique"}
    assert lignes(base) == avant

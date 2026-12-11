"""Expressions qui permettent de reconnaître un métier dans un titre."""

from jobbip.matching import EXPRESSIONS, METIERS, norm


class ExpressionRefusee(Exception):
    """L'expression ne peut pas entrer dans le dictionnaire ; le message dit pourquoi."""


def preparer(expression: str, metier: str) -> str:
    """Vérifie une expression proposée et la renvoie sous la forme cherchée dans les titres."""
    if metier not in METIERS:
        raise ExpressionRefusee(f"métier inconnu : {metier}. Choix possibles : {', '.join(METIERS)}")
    forme: str = norm(expression)
    if len(forme) < 2:
        raise ExpressionRefusee("expression trop courte")
    if forme in EXPRESSIONS:
        raise ExpressionRefusee(f"« {forme} » est déjà dans le dictionnaire ({EXPRESSIONS[forme]})")
    return forme

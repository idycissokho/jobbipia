"""Ajoute une expression au dictionnaire de métiers.

python -m jobbip.expressions ajouter "agent de quai" logistique
"""

import argparse
from collections.abc import Callable, Sequence

from jobbip.domaine.expressions import ExpressionRefusee, preparer
from jobbip.domaine.ports import DepotExpressions, DepotIndisponible
from jobbip.matching import METIERS
from jobbip.persistance.ouverture import ouvrir_expressions


def main(arguments: Sequence[str] | None = None, ouvrir: Callable[[], DepotExpressions] = ouvrir_expressions) -> int:
    p = argparse.ArgumentParser(prog="python -m jobbip.expressions", description="Dictionnaire de métiers")
    ajout = p.add_subparsers(dest="action", required=True).add_parser("ajouter", help="ajoute une expression")
    ajout.add_argument("expression", help="comme dans un titre d'offre, au singulier")
    ajout.add_argument("metier", help=", ".join(METIERS))
    a = p.parse_args(arguments)
    try:
        forme = preparer(a.expression, a.metier)
        ouvrir().ajouter(forme, a.metier)
    except (ExpressionRefusee, DepotIndisponible) as e:
        print(f"Rien n'est ajouté : {e}")
        return 1
    print(f"Ajoutée : « {forme} » -> {a.metier}. Elle servira au prochain python -m jobbip.pipeline")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

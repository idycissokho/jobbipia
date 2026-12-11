"""Vérifier les offres signalées comme louches.

python -m jobbip.signalements              # la liste, les plus signalées d'abord
python -m jobbip.signalements blanchir 12  # l'offre 12 est bonne : elle peut de nouveau être envoyée
"""

import argparse
import logging
from collections.abc import Callable, Sequence

from jobbip.domaine.ports import DepotIndisponible, DepotSignalements
from jobbip.persistance.ouverture import ouvrir_signalements


def main(arguments: Sequence[str] | None = None, ouvrir: Callable[[], DepotSignalements] = ouvrir_signalements) -> int:
    p = argparse.ArgumentParser(prog="python -m jobbip.signalements", description="Offres signalées")
    actions = p.add_subparsers(dest="action")
    actions.add_parser("blanchir", help="efface les signalements d'une offre vérifiée").add_argument("offre", type=int)
    a = p.parse_args(arguments)
    try:
        depot = ouvrir()
        if a.action == "blanchir":
            print(f"Offre {a.offre} : {depot.effacer(a.offre)} signalement(s) effacé(s)")
        else:
            for o in depot.lister():
                print(f"{o.nombre} × offre {o.id} : {o.titre}, {o.entreprise}\n    {o.lien}")
    except DepotIndisponible as e:
        logging.error("Base indisponible. %s", e)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

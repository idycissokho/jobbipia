"""Envoie les bips de l'heure, sans relire les sites : python -m jobbip.bipeur

À lancer à 7 h, 10 h, 13 h et 18 h, heure de Dakar (UTC), par une tâche planifiée (docs/mise-en-ligne.md).
Chacun reçoit au plus un bip par jour, au premier passage après l'heure qu'il a choisie.
"""

import logging
from collections.abc import Callable

from jobbip.bipeur.ouverture import ouvrir_bipeur
from jobbip.bipeur.service import Bipeur
from jobbip.pipeline import biper


def main(ouvrir: Callable[[], Bipeur] = ouvrir_bipeur) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    return 0 if biper(ouvrir) else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Le dernier passage gardé un moment en mémoire : GET /activite est appelée par chaque visiteur de l'accueil."""

import time
from collections.abc import Callable
from threading import Lock

from jobbip.domaine.passages import Passage
from jobbip.domaine.ports import DepotPassages

DUREE = 60  # secondes : les chiffres ne changent qu'une fois par jour


class DernierPassage:
    """Une lecture de la base par `duree` au plus. Une panne n'est jamais gardée : on relit à la demande suivante."""

    def __init__(self, duree: float = DUREE, horloge: Callable[[], float] = time.monotonic) -> None:
        self._duree = duree
        self._horloge = horloge
        self._lu: tuple[float, Passage | None] | None = None
        self._verrou = Lock()

    def dernier(self, depot: DepotPassages) -> Passage | None:
        with self._verrou:
            maintenant = self._horloge()
            if self._lu is None or maintenant - self._lu[0] >= self._duree:
                self._lu = (maintenant, depot.dernier())  # une exception laisse l'ancienne valeur de côté
            return self._lu[1]

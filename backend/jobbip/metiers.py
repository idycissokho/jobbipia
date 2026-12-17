"""Reconnaître le métier écrit par la personne, avec le dictionnaire complété par la base (F06, F27).

La base est lue au plus une fois par période ; en panne, le dernier dictionnaire lu (ou celui du code) sert.
Le texte de la personne n'est jamais gardé ni écrit dans un journal.
"""

import logging
import time
from collections.abc import Callable
from threading import Lock

from jobbip.domaine.metiers import Dictionnaire, Reconnaissance
from jobbip.domaine.ports import DepotExpressionsLues, DepotIndisponible
from jobbip.matching import EXPRESSIONS

DUREE = 600  # secondes : une expression ajoutée par Idy sert au plus tard 10 minutes après
journal = logging.getLogger(__name__)


class Metiers:
    def __init__(
        self,
        depot: DepotExpressionsLues | None,
        duree: float = DUREE,
        horloge: Callable[[], float] = time.monotonic,
    ) -> None:
        self._depot = depot
        self._duree = duree
        self._horloge = horloge
        self._dictionnaire = Dictionnaire(EXPRESSIONS)
        self._lu_le: float | None = None
        self._verrou = Lock()

    def reconnaitre(self, texte: str) -> Reconnaissance:
        return self._a_jour().reconnaitre(texte)

    def _a_jour(self) -> Dictionnaire:
        """La base est lue hors du verrou : lente ou en panne, elle ne bloque pas les autres demandes."""
        with self._verrou:
            maintenant = self._horloge()
            a_lire = self._depot is not None and (self._lu_le is None or maintenant - self._lu_le >= self._duree)
            if a_lire:
                self._lu_le = maintenant  # même en panne : on ne réessaie qu'à la période suivante
            dictionnaire = self._dictionnaire
        if not a_lire or self._depot is None:
            return dictionnaire
        try:
            dictionnaire = Dictionnaire({**EXPRESSIONS, **self._depot.validees()})
        except DepotIndisponible:
            journal.warning("dictionnaire de la base indisponible : le dernier lu sert")
            return dictionnaire
        with self._verrou:
            self._dictionnaire = dictionnaire
        return dictionnaire

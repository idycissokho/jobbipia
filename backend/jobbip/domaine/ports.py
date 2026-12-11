"""Interfaces dont les services ont besoin ; les adaptateurs les implémentent."""

from collections.abc import Sequence
from typing import Protocol

from jobbip.domaine.offres import Bilan, OffreVerifiee


class DepotIndisponible(Exception):
    """Les données ne peuvent pas être enregistrées ; le message ne contient aucun secret."""


class DepotOffres(Protocol):
    def synchroniser(self, offres: Sequence[OffreVerifiee]) -> Bilan:
        """Rend ces offres actives et désactive toutes les autres. Tout passe, ou rien ne change."""
        ...

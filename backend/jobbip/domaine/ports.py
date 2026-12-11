"""Interfaces dont les services ont besoin ; les adaptateurs les implémentent."""

from collections.abc import Mapping, Sequence
from typing import Protocol

from jobbip.domaine.offres import Bilan, OffreVerifiee


class DepotIndisponible(Exception):
    """Les données ne peuvent pas être enregistrées ; le message ne contient aucun secret."""


class DepotOffres(Protocol):
    def synchroniser(self, offres: Sequence[OffreVerifiee]) -> Bilan:
        """Rend ces offres actives et désactive toutes les autres. Tout passe, ou rien ne change."""
        ...


class DepotExpressions(Protocol):
    def completer(self, code: Mapping[str, str]) -> dict[str, str]:
        """Copie le dictionnaire du code (expression -> métier) et le renvoie avec les ajouts validés."""
        ...

    def ajouter(self, expression: str, metier: str) -> None:
        """Ajoute une expression choisie par Idy, ou valide celle que Groq a proposée."""
        ...

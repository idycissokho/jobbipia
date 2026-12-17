"""Une offre qui a passé tous les contrôles."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class OffreVerifiee:
    lien: str
    source: str
    titre: str
    entreprise: str
    ville: str
    contrat: str
    metiers: tuple[str, ...]
    annees: int | None  # expérience demandée, None si l'annonce n'en parle pas
    diplome: int | None  # années après le bac : 0 = Bac, -1 = BFEM
    date_limite: date | None  # None = « non précisée » dans l'annonce
    retrait_prevu_le: date | None  # date du site : ne jamais la montrer à l'utilisateur
    texte: str
    cle_doublon: str
    vue_le: date


@dataclass(frozen=True, slots=True)
class OffreActive:
    """Une offre à montrer : sans le texte complet, que les sites ne laissent pas republier, ni leur date."""

    id: int
    lien: str
    source: str
    titre: str
    entreprise: str
    ville: str
    contrat: str
    metiers: tuple[str, ...]
    annees: int | None
    diplome: int | None
    date_limite: date | None  # None = « non précisée »
    vue_le: date | None = None  # le jour où l'annonce a été lue : « Nouvelle » si c'est aujourd'hui


@dataclass(frozen=True, slots=True)
class OffreSignalee:
    id: int
    titre: str
    entreprise: str
    lien: str
    nombre: int


@dataclass(frozen=True, slots=True)
class Bilan:
    """Ce qui a changé dans le dépôt."""

    ajoutees: int
    modifiees: int
    desactivees: int

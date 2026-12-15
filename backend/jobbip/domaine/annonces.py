"""Ce qu'une source lit sur un site, avant tout contrôle. Les clés sont celles de `donnees/offres.json`."""

from typing import Required, TypedDict


class Annonce(TypedDict, total=False):
    """Une ligne d'une page de liste : au moins le site et le lien absolu de la fiche."""

    site: Required[str]
    lien: Required[str]
    titre: str
    entreprise: str
    ville: str
    limite: str | None  # AAAA-MM-JJ
    type: str | None


class Fiche(TypedDict, total=False):
    """Ce que dit la fiche complète. Une valeur absente de l'annonce reste vide : on n'invente rien."""

    titre: str
    entreprise: str
    ville: str
    limite: str | None  # AAAA-MM-JJ
    type: str | None
    texte: Required[str]
    anomalies: list[str]  # ce qui empêche de croire l'offre, vu à la lecture ; le contrôle l'écarte du CSV

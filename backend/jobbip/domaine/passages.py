"""Un passage de la chaîne : ce que le flux du matin montre. Des chiffres sur les annonces, rien sur les personnes."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class BilanSite:
    """Les chiffres d'un site, égaux à ceux du CSV du même lancement."""

    site: str
    lues: int  # annonces du site dans le JSON
    nouvelles: int  # lues pendant ce passage ; 0 sans collecte
    pretes: int  # vont en base : les « gardées »
    doublons: int
    expirees: int
    ecartees: int  # restent dans le JSON, hors du CSV
    en_panne: bool


@dataclass(frozen=True, slots=True)
class Passage:
    debut: datetime
    fin: datetime
    avec_collecte: bool  # faux avec --sans-collecte
    sites: tuple[BilanSite, ...]
    raisons: tuple[tuple[str, int], ...]  # (raison publique, annonces écartées), la plus fréquente d'abord

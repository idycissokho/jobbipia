"""Comptes : ce qu'une personne nous confie, et comment elle se connecte."""

from dataclasses import dataclass, field
from datetime import datetime

CONTRATS = ("cdi", "cdd", "stage", "freelance", "interim", "alternance")
# mêmes niveaux que `matching.diplome()` ; « aucun » est sous le BFEM
DIPLOMES = {"aucun": -2, "bfem": -1, "bac": 0, "bac+1": 1, "bac+2": 2, "bac+3": 3, "bac+4": 4, "bac+5": 5, "bac+8": 8}
LIENS_PAR_HEURE = 3  # mails envoyés à une même adresse
JOURS_POUR_CONFIRMER = 7


class LienInvalide(Exception):
    """Lien inconnu, déjà utilisé ou expiré ; on ne dit pas lequel."""


@dataclass(frozen=True)
class Inscription:
    prenom: str
    email: str  # en minuscules
    metiers: tuple[str, ...]
    ville: str | None  # None : tout le Sénégal
    annees: int
    diplome: int | None
    consentement_le: datetime

    @property
    def partout(self) -> bool:
        return self.ville is None


@dataclass(frozen=True)
class NouveauLien:
    """Seule l'empreinte du jeton est gardée : la base ne permet pas de se connecter."""

    empreinte: str
    cree_le: datetime
    expire_le: datetime


@dataclass(frozen=True)
class NouvelleSession:
    empreinte: str
    cree_le: datetime
    expire_le: datetime


@dataclass(frozen=True)
class Message:
    destinataire: str
    objet: str
    texte: str = field(repr=False)  # contient le lien de connexion

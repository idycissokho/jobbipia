"""Comptes : ce qu'une personne nous confie, et comment elle se connecte."""

from dataclasses import dataclass, field
from datetime import datetime

from jobbip.domaine.contacts import Canal

CONTRATS = ("cdi", "cdd", "stage", "freelance", "interim", "alternance")
# mêmes niveaux que `matching.diplome()` ; « aucun » est sous le BFEM
DIPLOMES = {"aucun": -2, "bfem": -1, "bac": 0, "bac+1": 1, "bac+2": 2, "bac+3": 3, "bac+4": 4, "bac+5": 5, "bac+8": 8}
RESERVES_AUX_DEBUTANTS = {"stage", "alternance"}
ANNEES_EXPERIMENTE = 2
LIENS_PAR_HEURE = 3  # mails envoyés à une même adresse
JOURS_POUR_CONFIRMER = 7
HEURES_BIP = (7, 10, 13, 18)  # heure de Dakar ; une autre valeur est refusée par la base
HEURE_BIP_AU_DEPART = 7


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
    canal: Canal = "email"
    telephone: str | None = None  # format E.164, à confirmer par la personne

    @property
    def partout(self) -> bool:
        return self.ville is None

    @property
    def contrats(self) -> tuple[str, ...]:
        return contrats_au_depart(self.annees)


@dataclass(frozen=True)
class Mission:
    """Profil et mission choisis par étapes, et le numéro où prévenir : le compte se crée sans mail (ADR 0006, 0007)."""

    prenom: str
    telephone: str  # format E.164, à confirmer par la personne
    metiers: tuple[str, ...]
    ville: str | None  # None : tout le Sénégal
    annees: int
    diplome: int | None
    contrats: tuple[str, ...]
    seuil: int
    heure_bip: int
    consentement_le: datetime

    @property
    def partout(self) -> bool:
        return self.ville is None


def contrats_au_depart(annees: int) -> tuple[str, ...]:
    """Acceptés au départ, modifiables dans le profil : un stage n'intéresse pas une personne expérimentée.

    Sert à l'inscription et à la recherche d'Aïda, pour qu'elle montre ce que le compte listera ensuite.
    """
    if annees < ANNEES_EXPERIMENTE:
        return CONTRATS
    return tuple(c for c in CONTRATS if c not in RESERVES_AUX_DEBUTANTS)


@dataclass(frozen=True)
class Criteres:
    """Ce que la personne cherche et peut changer quand elle veut."""

    prenom: str
    metiers: tuple[str, ...]
    ville: str | None  # None : tout le Sénégal
    contrats: tuple[str, ...]
    annees: int
    diplome: int | None
    seuil: int  # score à partir duquel on la bipe
    heure_bip: int = HEURE_BIP_AU_DEPART  # parmi HEURES_BIP


@dataclass(frozen=True)
class Compte:
    email: str | None  # None : compte créé avec le seul numéro WhatsApp
    criteres: Criteres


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
    html: str | None = field(default=None, repr=False)
    arret: str | None = field(default=None, repr=False)  # adresse que la boîte mail appelle pour désinscrire

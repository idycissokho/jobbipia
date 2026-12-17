"""Lire un CV (F29, ADR 0007) : PDF lu en mémoire, anonymisé, lu par l'IA, métier reconnu par le dictionnaire.

Rien n'est gardé ici : ni le fichier, ni le texte, ni le profil. La personne corrige d'abord ce qu'Aïda
a compris ; le fichier n'est gardé, chiffré, qu'une fois son compte créé (`CVs`).
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from jobbip.cv.coffre import Coffre
from jobbip.cv.pdf import texte_du_pdf
from jobbip.domaine.cv import CVRefuse, ProfilLu, anonymiser
from jobbip.domaine.metiers import Reconnaissance
from jobbip.domaine.ports import DepotCVs, LecteurCV
from jobbip.metiers import Metiers


@dataclass(frozen=True, slots=True)
class LectureFaite:
    envoye: str  # le texte exact parti vers l'IA, montré à la personne
    profil: ProfilLu
    reconnaissance: Reconnaissance  # le métier du CV, reconnu par le dictionnaire (F27)


class LectureCV:
    def __init__(self, lecteur: LecteurCV, metiers: Metiers) -> None:
        self._lecteur = lecteur
        self._metiers = metiers

    def lire(self, octets: bytes) -> LectureFaite:
        """Lève CVRefuse si le fichier ne se lit pas (rien ne part), LectureIndisponible si l'IA ne répond pas."""
        parcours = anonymiser(texte_du_pdf(octets))
        if parcours is None:
            raise CVRefuse("sections")
        profil = self._lecteur.lire(parcours)
        return LectureFaite(parcours, profil, self._metiers.reconnaitre(profil.metier))


class CVs:
    """Le fichier gardé, chiffré, jusqu'à ce que la personne le supprime ou supprime son compte."""

    def __init__(self, depot: DepotCVs, coffre: Coffre, horloge: Callable[[], datetime] | None = None) -> None:
        self._depot = depot
        self._coffre = coffre
        self._horloge = horloge or (lambda: datetime.now(UTC))

    def garder(self, utilisateur: int, octets: bytes) -> None:
        texte_du_pdf(octets)  # un PDF tapé, comme à la lecture ; sinon CVRefuse
        self._depot.garder(utilisateur, self._coffre.chiffrer(octets, utilisateur), self._horloge())

    def fichier(self, utilisateur: int) -> bytes | None:
        chiffre = self._depot.lire(utilisateur)
        return None if chiffre is None else self._coffre.dechiffrer(chiffre, utilisateur)

    def supprimer(self, utilisateur: int) -> bool:
        return self._depot.supprimer(utilisateur)

    def existe(self, utilisateur: int) -> bool:
        return self._depot.existe(utilisateur)

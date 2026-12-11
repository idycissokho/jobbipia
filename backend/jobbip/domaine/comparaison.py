"""Compare une personne à une offre, avec des raisons en français. Rien n'est supposé.

- « il manque » : l'annonce le demande et la personne ne l'a pas ;
- « à vérifier » : l'annonce ou le profil ne le dit pas.
"""

from dataclasses import dataclass
from datetime import date
from functools import lru_cache

from jobbip.domaine.comptes import Criteres
from jobbip.domaine.offres import OffreActive
from jobbip.matching import Faits, Offre, Profil, niveau, score

CONTRATS = {
    "cdi": "CDI",
    "cdd": "CDD",
    "stage": "Stage",
    "freelance": "Freelance",
    "interim": "Intérim",
    "alternance": "Alternance",
}
# les mêmes titres reviennent à chaque demande : c'était presque la moitié du temps de la liste
niveau_du_titre = lru_cache(maxsize=10_000)(niveau)


@dataclass(frozen=True, slots=True)
class Comparaison:
    score: int
    tu_as: tuple[str, ...]
    il_manque: tuple[str, ...]
    a_verifier: tuple[str, ...]


def comparer(personne: Criteres, offre: OffreActive, aujourd_hui: date) -> Comparaison | None:
    """None si l'offre est hors des critères : autre métier, autre ville, contrat refusé, date passée."""
    faits = Faits(list(offre.metiers), offre.contrat, offre.annees, niveau_du_titre(offre.titre), offre.diplome)
    points, _, _ = score(_profil(personne), _offre(offre), aujourd_hui, faits)
    if points is None:
        return None
    tu_as = ["Ton métier", offre.ville, CONTRATS.get(offre.contrat, offre.contrat)]
    il_manque: list[str] = []
    a_verifier: list[str] = []
    _comparer_experience(personne, offre.annees, tu_as, il_manque, a_verifier)
    _comparer_diplome(personne, offre.diplome, tu_as, il_manque, a_verifier)
    return Comparaison(points, tuple(tu_as), tuple(il_manque), tuple(a_verifier))


def _profil(personne: Criteres) -> Profil:
    return Profil(
        nom=personne.prenom,
        metiers=list(personne.metiers),
        ville=personne.ville or "",
        contrats=list(personne.contrats),
        annees=personne.annees,
        diplome=personne.diplome,
        partout=personne.ville is None,
    )


def _offre(offre: OffreActive) -> Offre:
    return Offre(titre=offre.titre, entreprise=offre.entreprise, ville=offre.ville, limite=offre.date_limite)


def _comparer_experience(
    personne: Criteres, demandees: int | None, tu_as: list[str], il_manque: list[str], a_verifier: list[str]
) -> None:
    if demandees is None:
        a_verifier.append("Expérience : non précisée")
    elif demandees == 0:
        tu_as.append("Débutant accepté")
    elif personne.annees >= demandees:
        tu_as.append(f"{_ans(demandees)} d'expérience")
    else:
        il_manque.append(f"{_ans(demandees)} d'expérience demandé{'s' if demandees > 1 else ''}")


def _comparer_diplome(
    personne: Criteres, demande: int | None, tu_as: list[str], il_manque: list[str], a_verifier: list[str]
) -> None:
    if demande is None:
        a_verifier.append("Diplôme : non précisé")
        return
    nom = {-1: "BFEM", 0: "Bac"}.get(demande, f"Bac+{demande}")
    if personne.diplome is None:
        a_verifier.append(f"{nom} demandé")
    elif personne.diplome >= demande:
        tu_as.append(nom)
    else:
        il_manque.append(f"{nom} demandé")


def _ans(nombre: int) -> str:
    return f"{nombre} an{'s' if nombre > 1 else ''}"

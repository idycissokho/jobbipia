"""Les offres qui correspondent à une personne."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime

from jobbip.domaine.comparaison import Comparaison, comparer
from jobbip.domaine.offres import OffreActive
from jobbip.domaine.ports import DepotProfils, Vitrine


@dataclass(frozen=True, slots=True)
class OffreTrouvee:
    offre: OffreActive
    comparaison: Comparaison | None  # None : hors des critères


@dataclass(frozen=True, slots=True)
class Page:
    total: int
    offres: list[OffreTrouvee]
    jour: date


class Recherche:
    def __init__(
        self,
        profils: DepotProfils,
        vitrine: Vitrine,
        horloge: Callable[[], datetime] = lambda: datetime.now(UTC),  # Dakar est à l'heure UTC
    ) -> None:
        self._profils = profils
        self._vitrine = vitrine
        self._horloge = horloge

    def aujourd_hui(self) -> date:
        return self._horloge().date()

    def offres(
        self, utilisateur: int, contrat: str | None = None, score_min: int = 0, debut: int = 0, nombre: int = 20
    ) -> Page:
        """La meilleure d'abord ; à score égal, la date limite la plus proche."""
        jour = self.aujourd_hui()
        compte = self._profils.lire(utilisateur)
        if compte is None:
            return Page(0, [], jour)
        trouvees: list[tuple[tuple[int, date, int], OffreTrouvee]] = []
        for offre in self._vitrine.pour_metiers(compte.criteres.metiers, jour):
            if contrat and offre.contrat != contrat:
                continue
            comparaison = comparer(compte.criteres, offre, jour)
            if comparaison and comparaison.score >= score_min:
                rang = (-comparaison.score, offre.date_limite or date.max, offre.id)
                trouvees.append((rang, OffreTrouvee(offre, comparaison)))
        trouvees.sort(key=lambda x: x[0])
        return Page(len(trouvees), [x for _, x in trouvees[debut : debut + nombre]], jour)

    def offre(self, utilisateur: int, identifiant: int) -> OffreTrouvee | None:
        """Une offre encore ouverte, même hors des critères : le lien d'un ancien bip doit marcher."""
        jour = self.aujourd_hui()
        compte, offre = self._profils.lire(utilisateur), self._vitrine.lire(identifiant, jour)
        return OffreTrouvee(offre, comparer(compte.criteres, offre, jour)) if compte and offre else None

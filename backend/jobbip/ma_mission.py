"""Ma mission (F28, ADR 0007) : le tableau du jour et « Relancer Aïda ».

La relance refait le tri sur les offres déjà en base, avec la mission telle qu'elle est maintenant.
Elle ne lit jamais un site : la collecte reste commune à tout le monde (`ClientPoli`).
"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from jobbip.domaine.bips import SEUIL_MINIMUM
from jobbip.domaine.comptes import Criteres
from jobbip.domaine.ports import DepotRelances
from jobbip.recherche import OffreTrouvee, Recherche

OFFRES_DU_JOUR = 3


class RelanceDejaFaite(Exception):
    """Déjà relancée aujourd'hui ; `attente` : secondes jusqu'à minuit, heure de Dakar."""

    def __init__(self, attente: int) -> None:
        super().__init__("déjà relancée aujourd'hui")
        self.attente = attente


@dataclass(frozen=True, slots=True)
class Tableau:
    criteres: Criteres
    jour: date
    offres: list[OffreTrouvee]  # les meilleures, dans ses critères
    pour_toi: int  # au-dessus de son seuil : celles qui peuvent la biper
    nouvelles: int  # dans ses critères et lues aujourd'hui
    relance_possible: bool


class MaMission:
    def __init__(self, recherche: Recherche, relances: DepotRelances) -> None:
        self._recherche = recherche
        self._relances = relances

    def tableau(self, utilisateur: int) -> Tableau | None:
        trouve = self._recherche.toutes(utilisateur)
        if trouve is None:
            return None
        criteres, offres = trouve
        jour = self._recherche.aujourd_hui()
        seuil = max(SEUIL_MINIMUM, criteres.seuil)
        return Tableau(
            criteres=criteres,
            jour=jour,
            offres=offres[:OFFRES_DU_JOUR],
            pour_toi=sum(1 for o in offres if o.comparaison and o.comparaison.score >= seuil),
            nouvelles=sum(1 for o in offres if o.offre.vue_le == jour),
            relance_possible=not self._relances.faite(utilisateur, jour),
        )

    def relancer(self, utilisateur: int) -> Tableau | None:
        """Note la relance d'abord : deux clics ou deux onglets, la base n'en laisse passer qu'une."""
        maintenant = self._recherche.maintenant()
        if not self._relances.noter(utilisateur, maintenant.date(), maintenant):
            raise RelanceDejaFaite(_jusqu_a_minuit(maintenant))
        return self.tableau(utilisateur)


def _jusqu_a_minuit(maintenant: datetime) -> int:
    minuit = datetime.combine(maintenant.date() + timedelta(days=1), time(), maintenant.tzinfo)
    return max(1, int((minuit - maintenant).total_seconds()))

"""Le métier écrit avec ses mots (F27) : sans compte, rien n'est gardé (ni base, ni cookie, ni journal)."""

from fastapi import APIRouter, Depends

from jobbip.api.dependances import LesServices, limiter_les_metiers
from jobbip.api.schemas import MetierEntree, ReconnaissanceSortie

routes = APIRouter(tags=["recherche"])


@routes.post("/metiers/reconnaitre", dependencies=[Depends(limiter_les_metiers)])
def reconnaitre_un_metier(corps: MetierEntree, services: LesServices) -> ReconnaissanceSortie:
    """Le métier reconnu par le dictionnaire, ou les expressions proches ; jamais d'IA."""
    return ReconnaissanceSortie.depuis(services.metiers.reconnaitre(corps.texte))

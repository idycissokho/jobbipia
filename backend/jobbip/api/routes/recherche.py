"""La recherche d'Aïda, sans compte (ADR 0006) : rien n'est gardé, ni en base, ni en cookie, ni dans les journaux."""

from fastapi import APIRouter, Depends

from jobbip.api.dependances import LesServices, limiter_les_recherches
from jobbip.api.schemas import OffresSortie, RechercheEntree

routes = APIRouter(tags=["recherche"])


@routes.post("/recherche", dependencies=[Depends(limiter_les_recherches)])
def chercher(corps: RechercheEntree, services: LesServices) -> OffresSortie:
    """Les 3 meilleures offres et leur nombre total, calculés comme GET /offres."""
    return OffresSortie.depuis(services.recherche.sans_compte(corps.criteres()))

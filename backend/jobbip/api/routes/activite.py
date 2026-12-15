"""Le flux du matin (ADR 0006) : les vrais chiffres du dernier passage de la chaîne, sans compte."""

from fastapi import APIRouter, Response

from jobbip.api.dependances import LesServices
from jobbip.api.schemas import ActiviteSortie

routes = APIRouter(tags=["activite"])


@routes.get(
    "/activite",
    response_model=ActiviteSortie,
    responses={204: {"description": "Aucun passage encore : rien à montrer, aucun chiffre inventé"}},
)
def activite(services: LesServices) -> ActiviteSortie | Response:
    passage = services.passages.dernier()
    if passage is None:
        return Response(status_code=204)
    return ActiviteSortie.depuis(passage)

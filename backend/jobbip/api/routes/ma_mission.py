"""Ma mission et « Relancer Aïda » (F28). L'identité vient de la session, jamais de l'adresse."""

from fastapi import APIRouter, HTTPException

from jobbip.api.dependances import LesServices, UtilisateurConnecte
from jobbip.api.schemas import TableauSortie
from jobbip.ma_mission import MaMission, RelanceDejaFaite, Tableau

routes = APIRouter(tags=["ma mission"])
DEJA_RELANCEE = "Tu as déjà relancé Aïda aujourd’hui. Reviens demain."


def _sortie(tableau: Tableau | None) -> TableauSortie:
    if tableau is None:  # compte supprimé entre-temps, dans un autre onglet
        raise HTTPException(401, "Connecte-toi pour continuer.")
    return TableauSortie.depuis(tableau)


@routes.get("/ma-mission")
def voir_ma_mission(moi: UtilisateurConnecte, services: LesServices) -> TableauSortie:
    return _sortie(MaMission(services.recherche, services.relances).tableau(moi))


@routes.post("/relance", responses={429: {"description": "Déjà relancée aujourd'hui ; Retry-After jusqu'à minuit"}})
def relancer_aida(moi: UtilisateurConnecte, services: LesServices) -> TableauSortie:
    """Refait le tri sur les offres en base, une fois par jour ; ne lit jamais un site."""
    try:
        return _sortie(MaMission(services.recherche, services.relances).relancer(moi))
    except RelanceDejaFaite as e:
        raise HTTPException(429, DEJA_RELANCEE, {"Retry-After": str(e.attente)}) from None

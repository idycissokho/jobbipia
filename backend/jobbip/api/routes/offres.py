"""Les offres de la personne connectée, avec leur score et les raisons."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from jobbip.api.dependances import LesServices, UtilisateurConnecte
from jobbip.api.schemas import FiltresOffres, OffreSortie, OffresSortie

routes = APIRouter(tags=["offres"])


@routes.get("/offres")
def mes_offres(
    filtres: Annotated[FiltresOffres, Query()], moi: UtilisateurConnecte, services: LesServices
) -> OffresSortie:
    """La meilleure d'abord. Sous 70, l'offre est visible mais ne bipe pas."""
    page = services.recherche.offres(moi, filtres.contrat, filtres.score_min, filtres.debut, filtres.nombre)
    return OffresSortie.depuis(page)


@routes.get("/offres/{identifiant}")
def une_offre(identifiant: int, moi: UtilisateurConnecte, services: LesServices) -> OffreSortie:
    trouvee = services.recherche.offre(moi, identifiant)
    if trouvee is None:
        raise HTTPException(404, "Cette offre n'est plus disponible.")
    return OffreSortie.depuis(trouvee, services.recherche.aujourd_hui())


@routes.post("/offres/{identifiant}/signalement", status_code=204)
def signaler(identifiant: int, moi: UtilisateurConnecte, services: LesServices) -> None:
    """Cette offre semble louche. Signaler deux fois ne compte qu'une fois."""
    if services.recherche.offre(moi, identifiant) is None:
        raise HTTPException(404, "Cette offre n'est plus disponible.")
    services.signalements.signaler(moi, identifiant)

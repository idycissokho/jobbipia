"""Les offres de la personne connectée, avec leur score et les raisons."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from jobbip.api.dependances import LesServices, UtilisateurConnecte, limiter_les_envois
from jobbip.api.schemas import EnvoiEntree, FiltresOffres, OffreSortie, OffresSortie
from jobbip.domaine.bips import NonEnvoyable
from jobbip.domaine.ports import EnvoiImpossible, EnvoiIncertain

routes = APIRouter(tags=["offres"])
journal = logging.getLogger(__name__)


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


@routes.post("/offres/{identifiant}/envoi", status_code=204, dependencies=[Depends(limiter_les_envois)])
def me_l_envoyer(identifiant: int, corps: EnvoiEntree, moi: UtilisateurConnecte, services: LesServices) -> None:
    """Par mail, ou sur le numéro WhatsApp confirmé de la personne."""
    try:
        services.bipeur.envoyer_une(moi, identifiant, corps.canal)
    except NonEnvoyable as e:
        raise HTTPException(409, str(e)) from None
    except (EnvoiImpossible, EnvoiIncertain) as e:
        journal.error("offre non envoyée à la demande (%s) : %s", corps.canal, e)
        raise HTTPException(503, "L'envoi n'a pas marché. Réessaie dans quelques minutes.") from None

"""La fin de la discussion avec Aïda : le compte se crée avec le numéro WhatsApp (ADR 0006)."""

from fastapi import APIRouter, Depends, HTTPException, Response

from jobbip.api.dependances import LaConfig, LeCookie, LesServices, ServiceComptes, limiter
from jobbip.api.routes.comptes import poser_cookie
from jobbip.api.schemas import MissionEntree, ReglagesSortie
from jobbip.domaine.contacts import Reglages

routes = APIRouter(tags=["comptes"])


@routes.post("/mission", status_code=201, dependencies=[Depends(limiter)])
def confier_ma_mission(
    corps: MissionEntree,
    comptes: ServiceComptes,
    services: LesServices,
    config: LaConfig,
    cookie: LeCookie,
    reponse: Response,
) -> ReglagesSortie:
    """Compte à confirmer : aucun bip avant que la personne envoie le code depuis ce numéro.

    La réponse est la même que le numéro ait déjà un compte ou non : elle ne donne accès qu'à ce nouveau compte.
    """
    if config.whatsapp is None:  # le numéro ne pourrait jamais être confirmé : rien n'est gardé
        raise HTTPException(503, "WhatsApp n'est pas disponible pour le moment.")
    session, moi = comptes.creer_mission(corps.mission(comptes.horloge()))
    poser_cookie(reponse, cookie, session)
    reglages = services.contacts.lire(moi)
    notre_numero = config.whatsapp.numero if config.whatsapp else None
    return ReglagesSortie.depuis(reglages or Reglages("whatsapp", corps.telephone), notre_numero)

"""Voir, corriger et supprimer ses informations. L'identité vient de la session, jamais de l'adresse."""

import logging

from fastapi import APIRouter, HTTPException, Response

from jobbip.api.dependances import LeCookie, LesServices, UtilisateurConnecte
from jobbip.api.schemas import ProfilEntree, ProfilSortie

routes = APIRouter(tags=["profil"])
journal = logging.getLogger(__name__)


@routes.get("/profil")
def voir_mon_profil(moi: UtilisateurConnecte, services: LesServices) -> ProfilSortie:
    compte = services.profils.lire(moi)
    if compte is None:  # supprimé entre-temps, dans un autre onglet
        raise HTTPException(401, "Connecte-toi pour continuer.")
    return ProfilSortie.depuis(compte, cv=services.cvs is not None and services.cvs.existe(moi))


@routes.put("/profil")
def modifier_mon_profil(corps: ProfilEntree, moi: UtilisateurConnecte, services: LesServices) -> ProfilSortie:
    services.profils.modifier(moi, corps.criteres())
    return voir_mon_profil(moi, services)


@routes.delete("/profil", status_code=204)
def tout_supprimer(moi: UtilisateurConnecte, services: LesServices, cookie: LeCookie, reponse: Response) -> None:
    services.profils.supprimer(moi)
    cookie.effacer(reponse)
    journal.info("compte supprimé")

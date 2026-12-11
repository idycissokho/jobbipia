"""Où recevoir les bips, les arrêter, et ce que WhatsApp nous transmet."""

from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response

from jobbip.api.dependances import LaConfig, LesServices, UtilisateurConnecte, limiter
from jobbip.api.schemas import ReglagesEntree, ReglagesSortie
from jobbip.bipeur.reception import Reception, signature_valable
from jobbip.config import AccesWhatsApp

WEBHOOK = "/whatsapp/webhook"
routes = APIRouter(tags=["bips"])


@routes.get("/bips")
def voir_mes_reglages(moi: UtilisateurConnecte, services: LesServices, config: LaConfig) -> ReglagesSortie:
    reglages = services.contacts.lire(moi)
    if reglages is None:  # compte supprimé entre-temps
        raise HTTPException(401, "Connecte-toi pour continuer.")
    return ReglagesSortie.depuis(reglages, config.whatsapp.numero if config.whatsapp else None)


@routes.put("/bips")
def modifier_mes_reglages(
    corps: ReglagesEntree, moi: UtilisateurConnecte, services: LesServices, config: LaConfig
) -> ReglagesSortie:
    services.contacts.modifier(moi, corps.canal, corps.telephone, corps.actifs, datetime.now(UTC))
    return voir_mes_reglages(moi, services, config)


@routes.post("/arret/{cle}", status_code=204, dependencies=[Depends(limiter)])
def ne_plus_recevoir(cle: UUID, services: LesServices) -> None:
    """Sans connexion, depuis un mail. La réponse ne dit pas si la clé existe."""
    services.contacts.arreter(cle, datetime.now(UTC))


def _acces(config: LaConfig) -> AccesWhatsApp:
    if config.whatsapp is None:
        raise HTTPException(404, "Not Found")
    return config.whatsapp


Acces = Annotated[AccesWhatsApp, Depends(_acces)]


@routes.get(WEBHOOK, include_in_schema=False)
def verifier_l_adresse(
    acces: Acces,
    mode: Annotated[str, Query(alias="hub.mode")] = "",
    jeton: Annotated[str, Query(alias="hub.verify_token")] = "",
    defi: Annotated[str, Query(alias="hub.challenge", max_length=200)] = "",
) -> Response:
    """Meta appelle cette adresse une fois, quand on la déclare."""
    if mode != "subscribe" or not acces.verification_valable(jeton):
        raise HTTPException(403, "Demande refusée.")
    return Response(defi, media_type="text/plain")


async def _corps_brut(requete: Request) -> bytes:
    return await requete.body()


@routes.post(WEBHOOK, include_in_schema=False)
def recevoir(
    requete: Request, acces: Acces, services: LesServices, corps: Annotated[bytes, Depends(_corps_brut)]
) -> Response:
    signature = requete.headers.get("x-hub-signature-256", "")
    if not signature_valable(acces.secret.get_secret_value(), corps, signature):
        raise HTTPException(403, "Demande refusée.")
    Reception(services.contacts).traiter(corps)
    return Response(status_code=200)

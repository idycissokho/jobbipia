"""Où recevoir les bips, les arrêter, et ce que WhatsApp nous transmet."""

import logging
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, Response

from jobbip.api.dependances import LaConfig, LesServices, UtilisateurConnecte, limiter
from jobbip.api.erreurs import ErreurDeChamp
from jobbip.api.schemas import ReglagesEntree, ReglagesSortie
from jobbip.bipeur.reception import Interrompu, Reception, Reponse, signature_valable
from jobbip.config import AccesWhatsApp
from jobbip.domaine.ports import EnvoiImpossible, EnvoiIncertain, Messagerie

WEBHOOK = "/whatsapp/webhook"
journal = logging.getLogger(__name__)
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
    actuels = services.contacts.lire(moi)
    if actuels and not actuels.a_un_mail:
        # sans mail, le numéro confirmé est le seul moyen de le joindre et de le connecter (ADR 0006)
        if corps.canal != "whatsapp":
            raise ErreurDeChamp("canal", "Ce compte n'a pas d'adresse mail : les bips passent par WhatsApp.")
        if corps.telephone != actuels.telephone:
            raise ErreurDeChamp("telephone", "Pour changer de numéro, refais ta recherche avec Aïda depuis le nouveau.")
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
    requete: Request,
    acces: Acces,
    services: LesServices,
    apres: BackgroundTasks,
    corps: Annotated[bytes, Depends(_corps_brut)],
) -> Response:
    signature = requete.headers.get("x-hub-signature-256", "")
    if not signature_valable(acces.secret.get_secret_value(), corps, signature):
        raise HTTPException(403, "Demande refusée.")
    try:
        reponses = Reception(services.contacts, services.comptes.lien_par_numero).traiter(corps)
    except Interrompu as e:
        # 503 : Meta renverra le lot ; ce qui est déjà fait en base est refait sans dommage
        _envoyer(services.messagerie, e.reponses, apres)
        return Response("Service indisponible.", status_code=503, background=apres)
    _envoyer(services.messagerie, reponses, apres)
    return Response(status_code=200)


def _envoyer(messagerie: Messagerie | None, reponses: list[Reponse], apres: BackgroundTasks) -> None:
    if messagerie:
        for reponse in reponses:
            apres.add_task(_repondre, messagerie, reponse)  # après la réponse : Meta n'attend pas


def _repondre(messagerie: Messagerie, reponse: Reponse) -> None:
    try:
        messagerie.envoyer_texte(reponse.telephone, reponse.texte)
    except (EnvoiImpossible, EnvoiIncertain) as e:
        journal.error("WhatsApp : réponse non envoyée (%s)", e)

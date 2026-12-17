"""Le CV (F29, ADR 0007) : lu sans compte et sans rien garder ; le fichier n'est gardé, chiffré, qu'avec un compte.

Le PDF arrive brut (`Content-Type: application/pdf`) et reste en mémoire : jamais de fichier temporaire.
Rien n'est écrit dans un journal, ni le fichier, ni le texte, ni le profil lu.
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from starlette.concurrency import run_in_threadpool

from jobbip.api.dependances import LesServices, UtilisateurConnecte, limiter_les_cv
from jobbip.api.erreurs import ErreurDeChamp
from jobbip.api.schemas import LectureDisponibleSortie, LectureSortie
from jobbip.cv.coffre import CoffreFerme
from jobbip.domaine.cv import TAILLE_MAX, CVRefuse, LectureIndisponible

routes = APIRouter(tags=["cv"])
journal = logging.getLogger(__name__)

PDF = "application/pdf"
INDISPONIBLE = "Je ne peux pas lire ton CV pour l’instant. Remplis ton profil toi-même, c’est rapide."
REFUS = {
    "pas_pdf": "Ce fichier n’est pas un PDF. Envoie ton CV en PDF, ou remplis ton profil toi-même.",
    "trop_lourd": "Ce fichier est trop lourd : 2 Mo et 6 pages au plus.",
    "illisible": "Je n’arrive pas à ouvrir ce PDF. Essaie un autre fichier, ou remplis ton profil toi-même.",
    "scan": "Ce PDF est une photo ou un scan : je ne lis que les CV tapés à l’ordinateur. "
    "Remplis ton profil toi-même, c’est rapide.",
    "sections": "Je ne trouve pas tes expériences ni tes diplômes dans ce CV. "
    "Remplis ton profil toi-même, c’est rapide.",
}
CORPS_PDF = {"content": {PDF: {"schema": {"type": "string", "format": "binary"}}}, "required": True}


async def _pdf(requete: Request) -> bytes:
    if requete.headers.get("content-type", "").split(";")[0].strip() != PDF:
        raise ErreurDeChamp("fichier", REFUS["pas_pdf"])
    octets = await requete.body()  # la taille est déjà bornée par les protections communes (main.py)
    if len(octets) > TAILLE_MAX:
        raise ErreurDeChamp("fichier", REFUS["trop_lourd"])
    return octets


@routes.get("/cv/lecture")
def lecture_disponible(services: LesServices) -> LectureDisponibleSortie:
    return LectureDisponibleSortie(disponible=services.lecture_cv is not None and services.cvs is not None)


@routes.post("/cv/lire", dependencies=[Depends(limiter_les_cv)], openapi_extra={"requestBody": CORPS_PDF})
async def lire_un_cv(requete: Request, services: LesServices) -> LectureSortie:
    """Ce qu'Aïda a compris du CV. Seul le parcours anonymisé part vers l'IA ; rien n'est gardé."""
    if services.lecture_cv is None or services.cvs is None:
        raise HTTPException(503, INDISPONIBLE)
    octets = await _pdf(requete)
    try:
        lu = await run_in_threadpool(services.lecture_cv.lire, octets)
    except CVRefuse as refus:
        raise ErreurDeChamp("fichier", REFUS[refus.raison]) from None
    except LectureIndisponible:
        raise HTTPException(503, INDISPONIBLE) from None
    return LectureSortie.depuis(lu)


@routes.put("/cv", status_code=204, dependencies=[Depends(limiter_les_cv)], openapi_extra={"requestBody": CORPS_PDF})
async def garder_mon_cv(requete: Request, moi: UtilisateurConnecte, services: LesServices) -> None:
    """Garde le fichier, chiffré, à la place de l'ancien."""
    if services.cvs is None:
        raise HTTPException(503, INDISPONIBLE)
    octets = await _pdf(requete)
    try:
        await run_in_threadpool(services.cvs.garder, moi, octets)
    except CVRefuse as refus:
        raise ErreurDeChamp("fichier", REFUS[refus.raison]) from None


@routes.get("/cv", response_class=Response, responses={200: {"content": {PDF: {}}}, 404: {}})
def telecharger_mon_cv(moi: UtilisateurConnecte, services: LesServices) -> Response:
    try:
        fichier = services.cvs.fichier(moi) if services.cvs else None
    except CoffreFerme:
        journal.error("un CV gardé ne se déchiffre pas : clé changée ou ligne modifiée")
        raise HTTPException(500, "Ton CV ne peut pas être ouvert. Envoie-le de nouveau.") from None
    if fichier is None:
        raise HTTPException(404, "Aucun CV gardé.")
    return Response(fichier, media_type=PDF, headers={"Content-Disposition": 'attachment; filename="mon-cv.pdf"'})


@routes.delete("/cv", status_code=204)
def supprimer_mon_cv(moi: UtilisateurConnecte, services: LesServices) -> None:
    if services.cvs is not None:
        services.cvs.supprimer(moi)

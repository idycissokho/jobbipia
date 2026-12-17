"""Application FastAPI : protections communes à toutes les routes."""

import logging
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from jobbip.api.cache import DernierPassage
from jobbip.api.dependances import Cookie, Services
from jobbip.api.erreurs import ErreurDeChamp
from jobbip.api.limites import LimiteDebit
from jobbip.api.routes.activite import routes as routes_activite
from jobbip.api.routes.bips import WEBHOOK
from jobbip.api.routes.bips import routes as routes_bips
from jobbip.api.routes.comptes import routes as routes_comptes
from jobbip.api.routes.cv import routes as routes_cv
from jobbip.api.routes.ma_mission import routes as routes_ma_mission
from jobbip.api.routes.metiers import routes as routes_metiers
from jobbip.api.routes.mission import routes as routes_mission
from jobbip.api.routes.offres import routes as routes_offres
from jobbip.api.routes.profil import routes as routes_profil
from jobbip.api.routes.recherche import routes as routes_recherche
from jobbip.api.schemas import MESSAGE_PAR_DEFAUT, MESSAGES, ErreursSortie, MessageSortie
from jobbip.config import Configuration
from jobbip.domaine.cv import TAILLE_MAX
from jobbip.domaine.ports import DepotIndisponible

Suite = Callable[[Request], Awaitable[Response]]

CORPS_MAX = 16_000  # octets
CORPS_MAX_WHATSAPP = 3_000_000  # Meta regroupe ses messages
CORPS_MAX_CV = TAILLE_MAX + 1  # un octet de plus : la route dit elle-même « trop lourd »
CHEMINS_CV = {"/cv", "/cv/lire"}
LECTURES = {"GET", "HEAD", "OPTIONS"}
DOCUMENTATION = "/docs"
# Au Sénégal, beaucoup de téléphones partagent la même adresse IP : la limite reste large.
DEMANDES, FENETRE = 30, 600  # par adresse, en secondes
ENVOIS = 5  # offres qu'une personne peut se faire envoyer par heure
RECHERCHES = 20  # par adresse et par FENETRE : Aïda, sans compte
PROPOSITIONS_METIER = 150  # par adresse et par FENETRE : une demande à chaque pause de la frappe
LECTURES_CV = 10  # par adresse et par FENETRE : chaque lecture prend sur le quota gratuit de Gemini

journal = logging.getLogger(__name__)


def _refus(statut: int, message: str, en_tetes: dict[str, str] | None = None) -> JSONResponse:
    return JSONResponse({"message": message}, statut, en_tetes)


def _corps_refuse(requete: Request) -> JSONResponse | None:
    if "transfer-encoding" in requete.headers:
        return _refus(411, "Taille du message inconnue.")
    chemin = requete.url.path
    maximum = CORPS_MAX_WHATSAPP if chemin == WEBHOOK else CORPS_MAX_CV if chemin in CHEMINS_CV else CORPS_MAX
    if int(requete.headers.get("content-length") or 0) > maximum:
        return _refus(413, "Message trop lourd.")
    return None


def _origine_refusee(requete: Request, config: Configuration) -> bool:
    """Un navigateur indique toujours de quel site vient une demande qui modifie (protection CSRF)."""
    origine = requete.headers.get("origin")
    if requete.method in LECTURES or origine is None or origine == config.url_site:
        return False
    memes = config.en_local and origine == str(requete.base_url).rstrip("/")  # /docs
    return not memes


def _proteger(application: FastAPI, config: Configuration) -> None:
    @application.middleware("http")
    async def protections(requete: Request, suite: Suite) -> Response:
        if _origine_refusee(requete, config):
            journal.warning("demande refusée : elle vient d'un autre site")
            reponse: Response = _refus(403, "Demande refusée.")
        else:
            reponse = _corps_refuse(requete) or await suite(requete)
        reponse.headers["X-Content-Type-Options"] = "nosniff"
        reponse.headers["Referrer-Policy"] = "no-referrer"
        reponse.headers["Cache-Control"] = "no-store"
        if not config.en_local:
            reponse.headers["Strict-Transport-Security"] = "max-age=31536000"
        if requete.url.path != DOCUMENTATION:  # cette page, locale seulement, charge ses scripts ailleurs
            reponse.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        return reponse


def _traduire_les_erreurs(application: FastAPI) -> None:
    @application.exception_handler(RequestValidationError)
    def entree_invalide(_: Request, erreur: RequestValidationError) -> JSONResponse:
        """Un message par champ, sans renvoyer la valeur reçue."""
        lieux = [e["loc"][1:2] for e in erreur.errors()]  # une position, et non un nom, si le JSON est mal formé
        champs = [lieu[0] if lieu and isinstance(lieu[0], str) else "corps" for lieu in lieux]
        return JSONResponse({"erreurs": {c: MESSAGES.get(c, MESSAGE_PAR_DEFAUT) for c in champs}}, 422)

    @application.exception_handler(ErreurDeChamp)
    def champ_refuse(_: Request, erreur: ErreurDeChamp) -> JSONResponse:
        return JSONResponse({"erreurs": {erreur.champ: erreur.message}}, 422)

    @application.exception_handler(HTTPException)
    def refus(_: Request, erreur: HTTPException) -> JSONResponse:
        return _refus(erreur.status_code, str(erreur.detail), dict(erreur.headers or {}))

    @application.exception_handler(DepotIndisponible)
    def base_en_panne(_: Request, erreur: DepotIndisponible) -> JSONResponse:
        journal.error("base indisponible : %s", erreur)
        return _refus(503, "Service indisponible. Réessaie dans quelques minutes.")


def creer_application(
    config: Configuration,
    services: Services,
    limite: LimiteDebit | None = None,
    limite_recherche: LimiteDebit | None = None,
    limite_metiers: LimiteDebit | None = None,
    limite_cv: LimiteDebit | None = None,
) -> FastAPI:
    application = FastAPI(
        title="JobBip IA",
        docs_url=DOCUMENTATION if config.en_local else None,
        openapi_url="/openapi.json" if config.en_local else None,
        redoc_url=None,
        responses={422: {"model": ErreursSortie}, "default": {"model": MessageSortie}},
    )
    application.state.services = services
    application.state.config = config
    application.state.limite = limite or LimiteDebit(DEMANDES, FENETRE)
    application.state.limite_envois = LimiteDebit(ENVOIS, 3600)
    application.state.limite_recherche = limite_recherche or LimiteDebit(RECHERCHES, FENETRE)
    application.state.limite_metiers = limite_metiers or LimiteDebit(PROPOSITIONS_METIER, FENETRE)
    application.state.limite_cv = limite_cv or LimiteDebit(LECTURES_CV, FENETRE)
    application.state.cookie = Cookie(config)
    application.state.activite = DernierPassage()
    _proteger(application, config)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[config.url_site],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Content-Type"],
    )
    _traduire_les_erreurs(application)
    toutes = (
        routes_comptes,
        routes_mission,
        routes_profil,
        routes_offres,
        routes_recherche,
        routes_metiers,
        routes_cv,
        routes_ma_mission,
        routes_activite,
        routes_bips,
    )
    for routes in toutes:
        application.include_router(routes)
    return application

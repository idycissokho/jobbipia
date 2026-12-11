"""Inscription, connexion par lien magique et déconnexion."""

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response

from jobbip.api.dependances import Cookie, JetonDeSession, ServiceComptes, UtilisateurConnecte, limiter
from jobbip.api.schemas import ConnexionEntree, InscriptionEntree, LienEntree, MessageSortie
from jobbip.comptes import DUREE_SESSION
from jobbip.domaine.comptes import LienInvalide

# la même réponse que l'adresse soit connue ou non
REPONSE = MessageSortie(message="Si cette adresse est bonne, un lien de connexion vient d'y être envoyé.")

routes = APIRouter(tags=["comptes"])


@routes.post("/inscription", status_code=202, dependencies=[Depends(limiter)])
def s_inscrire(corps: InscriptionEntree, comptes: ServiceComptes, apres: BackgroundTasks) -> MessageSortie:
    message = comptes.inscrire(corps.inscription(comptes.horloge()))
    if message:
        apres.add_task(comptes.envoyer, message)  # après la réponse : sa durée ne dit pas si un mail part
    return REPONSE


@routes.post("/connexion/lien", status_code=202, dependencies=[Depends(limiter)])
def demander_un_lien(corps: LienEntree, comptes: ServiceComptes, apres: BackgroundTasks) -> MessageSortie:
    message = comptes.demander_lien(corps.email)
    if message:
        apres.add_task(comptes.envoyer, message)
    return REPONSE


@routes.post("/connexion", status_code=204, dependencies=[Depends(limiter)])
def se_connecter(corps: ConnexionEntree, comptes: ServiceComptes, requete: Request, reponse: Response) -> None:
    try:
        session = comptes.ouvrir_session(corps.jeton)
    except LienInvalide:
        raise HTTPException(400, "Ce lien ne marche plus. Demandes-en un nouveau.") from None
    cookie: Cookie = requete.app.state.cookie
    reponse.set_cookie(
        cookie.nom,
        session,
        max_age=int(DUREE_SESSION.total_seconds()),
        path="/",
        httponly=True,
        secure=cookie.securise,
        samesite="lax",
    )


@routes.get("/connexion", status_code=204)
def suis_je_connecte(_: UtilisateurConnecte) -> None:
    """204 si la personne est connectée, 401 sinon."""


@routes.post("/deconnexion", status_code=204)
def se_deconnecter(jeton: JetonDeSession, comptes: ServiceComptes, requete: Request, reponse: Response) -> None:
    if jeton:
        comptes.fermer_session(jeton)
    cookie: Cookie = requete.app.state.cookie
    reponse.delete_cookie(cookie.nom, path="/", httponly=True, secure=cookie.securise, samesite="lax")

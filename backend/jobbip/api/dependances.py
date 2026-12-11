"""Ce dont les routes ont besoin, fourni par `creer_application`."""

from typing import Annotated

from fastapi import Depends, HTTPException, Request

from jobbip.api.limites import LimiteDebit, reseau
from jobbip.comptes import Comptes
from jobbip.config import Configuration


def _comptes(requete: Request) -> Comptes:
    comptes: Comptes = requete.app.state.comptes
    return comptes


ServiceComptes = Annotated[Comptes, Depends(_comptes)]


def limiter(requete: Request) -> None:
    limite: LimiteDebit = requete.app.state.limite
    attente = limite.attente(reseau(requete.client.host if requete.client else ""))
    if attente:
        raise HTTPException(429, "Trop de demandes. Réessaie plus tard.", {"Retry-After": str(attente)})


class Cookie:
    """Cookie de session, illisible par JavaScript. En https, le préfixe `__Host-` empêche un autre site de l'écrire."""

    def __init__(self, config: Configuration) -> None:
        self.securise = not config.en_local
        self.nom = "__Host-session" if self.securise else "session"


def jeton_de_session(requete: Request) -> str | None:
    cookie: Cookie = requete.app.state.cookie
    return requete.cookies.get(cookie.nom)


JetonDeSession = Annotated[str | None, Depends(jeton_de_session)]


def utilisateur_connecte(comptes: ServiceComptes, jeton: JetonDeSession) -> int:
    """L'identifiant vient toujours de la session, jamais de l'adresse ni du corps de la requête."""
    identifiant = comptes.utilisateur(jeton) if jeton else None
    if identifiant is None:
        raise HTTPException(401, "Connecte-toi pour continuer.")
    return identifiant


UtilisateurConnecte = Annotated[int, Depends(utilisateur_connecte)]

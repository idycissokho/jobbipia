"""Ce dont les routes ont besoin, fourni par `creer_application`."""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Annotated

from fastapi import Depends, HTTPException, Request, Response

from jobbip.api.limites import LimiteDebit, reseau
from jobbip.bipeur.service import Bipeur
from jobbip.comptes import Comptes
from jobbip.config import Configuration
from jobbip.domaine.passages import Passage
from jobbip.domaine.ports import (
    DepotContacts,
    DepotIndisponible,
    DepotPassages,
    DepotProfils,
    DepotRelances,
    DepotSignalements,
    Messagerie,
)
from jobbip.lecture_cv import CVs, LectureCV
from jobbip.metiers import Metiers
from jobbip.recherche import Recherche


class AucuneRelance:
    """Pour une API lancée sans les relances : « Relancer Aïda » est refusé, rien n'est inventé."""

    def noter(self, utilisateur: int, jour: date, le: datetime) -> bool:
        raise DepotIndisponible("relances non branchées")

    def faite(self, utilisateur: int, jour: date) -> bool:
        return True


class AucunPassage:
    """Pour une API lancée sans les passages : le flux reste vide, il n'invente rien."""

    def enregistrer(self, passage: Passage) -> None:
        raise NotImplementedError

    def dernier(self) -> Passage | None:
        return None


@dataclass(frozen=True)
class Services:
    comptes: Comptes
    profils: DepotProfils
    recherche: Recherche
    contacts: DepotContacts
    signalements: DepotSignalements
    bipeur: Bipeur
    passages: DepotPassages = field(default_factory=AucunPassage)
    messagerie: Messagerie | None = None  # None : WhatsApp n'est pas configuré, on ne répond pas
    metiers: Metiers = field(default_factory=lambda: Metiers(None))  # sans base : le dictionnaire du code
    relances: DepotRelances = field(default_factory=AucuneRelance)
    lecture_cv: LectureCV | None = None  # None : Gemini n'est pas configuré, la personne remplit elle-même
    cvs: CVs | None = None  # None : pas de clé pour chiffrer, aucun fichier n'est gardé


def _services(requete: Request) -> Services:
    services: Services = requete.app.state.services
    return services


LesServices = Annotated[Services, Depends(_services)]


def _config(requete: Request) -> Configuration:
    config: Configuration = requete.app.state.config
    return config


LaConfig = Annotated[Configuration, Depends(_config)]


def _comptes(services: LesServices) -> Comptes:
    return services.comptes


ServiceComptes = Annotated[Comptes, Depends(_comptes)]


def _par_adresse(requete: Request, limite: LimiteDebit) -> None:
    attente = limite.attente(reseau(requete.client.host if requete.client else ""))
    if attente:
        raise HTTPException(429, "Trop de demandes. Réessaie plus tard.", {"Retry-After": str(attente)})


def limiter(requete: Request) -> None:
    _par_adresse(requete, requete.app.state.limite)


def limiter_les_recherches(requete: Request) -> None:
    """Un compteur à part : chercher avec Aïda ne prend rien sur l'inscription et la connexion."""
    _par_adresse(requete, requete.app.state.limite_recherche)


def limiter_les_metiers(requete: Request) -> None:
    """Un compteur à part : la saisie du métier demande des propositions à chaque pause de la frappe."""
    _par_adresse(requete, requete.app.state.limite_metiers)


def limiter_les_cv(requete: Request) -> None:
    """Un compteur à part pour lire et garder un CV : chaque lecture prend sur le quota gratuit de Gemini."""
    _par_adresse(requete, requete.app.state.limite_cv)


class Cookie:
    """Cookie de session, illisible par JavaScript. En https, le préfixe `__Host-` empêche un autre site de l'écrire."""

    def __init__(self, config: Configuration) -> None:
        self.securise = not config.en_local
        self.nom = "__Host-session" if self.securise else "session"

    def effacer(self, reponse: Response) -> None:
        reponse.delete_cookie(self.nom, path="/", httponly=True, secure=self.securise, samesite="lax")


def _cookie(requete: Request) -> Cookie:
    cookie: Cookie = requete.app.state.cookie
    return cookie


LeCookie = Annotated[Cookie, Depends(_cookie)]


def jeton_de_session(requete: Request, cookie: LeCookie) -> str | None:
    return requete.cookies.get(cookie.nom)


JetonDeSession = Annotated[str | None, Depends(jeton_de_session)]


def utilisateur_connecte(comptes: ServiceComptes, jeton: JetonDeSession) -> int:
    """L'identifiant vient toujours de la session, jamais de l'adresse ni du corps de la requête."""
    identifiant = comptes.utilisateur(jeton) if jeton else None
    if identifiant is None:
        raise HTTPException(401, "Connecte-toi pour continuer.")
    return identifiant


UtilisateurConnecte = Annotated[int, Depends(utilisateur_connecte)]


def limiter_les_envois(requete: Request, moi: UtilisateurConnecte) -> None:
    """Chaque WhatsApp est payant : quelques offres par heure suffisent à une personne."""
    limite: LimiteDebit = requete.app.state.limite_envois
    attente = limite.attente(str(moi))
    if attente:
        raise HTTPException(429, "Trop de demandes. Réessaie plus tard.", {"Retry-After": str(attente)})

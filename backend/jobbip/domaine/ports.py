"""Interfaces dont les services ont besoin ; les adaptateurs les implémentent."""

from collections.abc import Mapping, Sequence
from datetime import date, datetime
from typing import Protocol, runtime_checkable
from uuid import UUID

from jobbip.domaine.annonces import Annonce, Fiche
from jobbip.domaine.bips import Bip, Destinataire
from jobbip.domaine.comptes import Compte, Criteres, Inscription, Message, Mission, NouveauLien, NouvelleSession
from jobbip.domaine.contacts import Canal, DejaRelie, NumeroConfirme, Reglages
from jobbip.domaine.cv import ProfilLu
from jobbip.domaine.offres import Bilan, OffreActive, OffreSignalee, OffreVerifiee
from jobbip.domaine.passages import Passage


class DepotIndisponible(Exception):
    """Les données ne peuvent pas être enregistrées ; le message ne contient aucun secret."""


class EnvoiImpossible(Exception):
    """Le mail n'est pas parti ; le message ne contient ni adresse ni secret."""


class DestinataireRefuse(EnvoiImpossible):
    """Cette adresse ou ce numéro est refusé : le canal, lui, marche pour les autres."""


class EnvoiIncertain(Exception):
    """Le message est peut-être parti : le renvoyer risquerait un doublon."""


@runtime_checkable
class SourceOffres(Protocol):
    """Un site d'offres. Elle ne fait que lire du HTML : c'est la collecte qui demande les pages."""

    @property
    def nom(self) -> str: ...

    @property
    def racine(self) -> str:
        """https://site, sans barre finale."""
        ...

    @property
    def pages(self) -> Sequence[str]:
        """Chemins des pages de liste, en nombre borné."""
        ...

    def liste(self, chemin: str, html: str) -> list[Annonce]:
        """Les annonces d'une page de liste, avec des liens absolus vers ce site seulement."""
        ...

    def fiche(self, html: str) -> Fiche | None:
        """None si la page n'a plus la forme attendue."""
        ...


class DepotOffres(Protocol):
    def synchroniser(self, offres: Sequence[OffreVerifiee]) -> Bilan:
        """Rend ces offres actives et désactive toutes les autres. Tout passe, ou rien ne change."""
        ...


class DepotExpressions(Protocol):
    def completer(self, code: Mapping[str, str]) -> dict[str, str]:
        """Copie le dictionnaire du code (expression -> métier) et le renvoie avec les ajouts validés."""
        ...

    def ajouter(self, expression: str, metier: str) -> None:
        """Ajoute une expression choisie par Idy, ou valide celle que Groq a proposée."""
        ...


class DepotExpressionsLues(Protocol):
    def validees(self) -> dict[str, str]:
        """Les expressions ajoutées et validées (Idy, Groq validée), sans rien modifier ; pas celles du code."""
        ...


class DepotComptes(Protocol):
    def inscrire(self, inscription: Inscription, lien: NouveauLien) -> str | None:
        """Crée le compte et son lien ; c'est l'ouverture du lien qui confirme cette inscription.

        Renvoie le prénom à saluer, ou None si cette adresse a déjà reçu trop de liens.
        """
        ...

    def ajouter_lien(self, email: str, lien: NouveauLien) -> str | None:
        """Le prénom à saluer, ou None si l'adresse est inconnue ou a déjà reçu trop de liens."""
        ...

    def creer_avec_numero(self, mission: Mission, session: NouvelleSession) -> int:
        """Crée un compte non confirmé et sa session, et renvoie son identifiant.

        C'est le code envoyé depuis le numéro qui le confirmera.
        """
        ...

    def ajouter_lien_numero(self, telephone: str, lien: NouveauLien) -> str | None:
        """Le prénom à saluer, ou None si le numéro n'est pas confirmé ou a déjà reçu trop de liens."""
        ...

    def ouvrir_session(self, empreinte_lien: str, session: NouvelleSession) -> bool:
        """Utilise le lien et confirme l'adresse. Faux si le lien est inconnu, déjà utilisé ou expiré."""
        ...

    def utilisateur(self, empreinte: str, maintenant: datetime) -> int | None:
        """L'identifiant de la personne connectée, si la session est encore valable."""
        ...

    def fermer_session(self, empreinte: str) -> None: ...

    def purger(self, maintenant: datetime) -> None:
        """Efface les liens et sessions périmés, et les comptes jamais confirmés."""
        ...


class DepotProfils(Protocol):
    def lire(self, utilisateur: int) -> Compte | None:
        """None si le compte vient d'être supprimé."""
        ...

    def modifier(self, utilisateur: int, criteres: Criteres) -> None: ...

    def supprimer(self, utilisateur: int) -> None:
        """Efface le compte et tout ce qui s'y rattache : profil, sessions, liens, envois."""
        ...


class Vitrine(Protocol):
    """Les offres à montrer : actives et non expirées."""

    def pour_metiers(self, metiers: tuple[str, ...], aujourd_hui: date) -> list[OffreActive]: ...

    def lire(self, offre: int, aujourd_hui: date) -> OffreActive | None: ...


class DepotContacts(Protocol):
    """Où joindre une personne, et son droit de ne plus l'être."""

    def lire(self, utilisateur: int) -> Reglages | None: ...

    def modifier(self, utilisateur: int, canal: Canal, telephone: str | None, actifs: bool, jour: datetime) -> None:
        """Un nouveau numéro devra être confirmé."""
        ...

    def confirmer(self, telephone: str, code: str, jour: datetime) -> NumeroConfirme | DejaRelie | None:
        """Le numéro a envoyé le code de son compte : il appartient bien à cette personne.

        Un compte sans mail est confirmé par là ; un compte avec mail doit d'abord avoir ouvert le lien du mail.
        Si un autre compte a déjà confirmé ce numéro, rien ne change avant le OUI (`transferer`).
        """
        ...

    def transferer(self, telephone: str, jour: datetime) -> NumeroConfirme | None:
        """OUI reçu de ce numéro peu après `DejaRelie` : le dernier qui a prouvé garde le numéro.

        L'ancien compte le perd ; sans mail, il n'est plus joignable et il est effacé. None s'il n'y a rien à faire.
        """
        ...

    def arreter(self, cle: UUID, jour: datetime) -> None:
        """Lien « ne plus recevoir » d'un mail."""
        ...

    def arreter_numero(self, telephone: str, jour: datetime) -> None:
        """« STOP » reçu par WhatsApp."""
        ...


class DepotEnvois(Protocol):
    def destinataires(self, jour: date, heure: int) -> list[Destinataire]:
        """Les personnes à biper ce jour, dont l'heure choisie est passée : un passage manqué est rattrapé."""
        ...

    def destinataire(self, utilisateur: int) -> Destinataire | None:
        """La personne elle-même, même si elle a déjà été bipée ou a arrêté les bips."""
        ...

    def a_eviter(self, utilisateur: int) -> set[int]:
        """Les offres déjà reçues, celles que la personne a signalées, et celles que beaucoup ont signalées."""
        ...

    def reserver(self, utilisateur: int, offre: int, jour: date, canal: Canal, score: int) -> bool:
        """Prend le seul envoi du jour avant d'envoyer. Faux s'il est déjà pris."""
        ...

    def confirmer(self, utilisateur: int, jour: date, envoye_le: datetime) -> None: ...

    def annuler(self, utilisateur: int, jour: date) -> None:
        """L'envoi a échoué : le prochain passage réessaiera."""
        ...


class DepotRelances(Protocol):
    """« Relancer Aïda » : une fois par jour et par personne, garanti par la base."""

    def noter(self, utilisateur: int, jour: date, le: datetime) -> bool:
        """Faux si la personne a déjà relancé Aïda ce jour-là."""
        ...

    def faite(self, utilisateur: int, jour: date) -> bool: ...


class DepotSignalements(Protocol):
    def signaler(self, utilisateur: int, offre: int) -> None:
        """Une seule fois par personne et par offre."""
        ...

    def lister(self) -> list[OffreSignalee]:
        """Les offres signalées encore visibles, les plus signalées d'abord."""
        ...

    def effacer(self, offre: int) -> int:
        """L'offre a été vérifiée. Renvoie le nombre de signalements effacés."""
        ...


class DepotPassages(Protocol):
    """Les passages de la chaîne, pour le flux du matin."""

    def enregistrer(self, passage: Passage) -> None: ...

    def dernier(self) -> Passage | None:
        """Le plus récent par heure de début ; None s'il n'y en a jamais eu."""
        ...


class CanalBip(Protocol):
    def envoyer(self, bip: Bip) -> None:
        """Lève `EnvoiImpossible` si rien n'est parti, `EnvoiIncertain` si on ne le sait pas."""
        ...


class Messagerie(Protocol):
    def envoyer_texte(self, telephone: str, texte: str) -> None:
        """Réponse libre dans une conversation ouverte par la personne. Mêmes erreurs que `CanalBip`."""
        ...


class Courrier(Protocol):
    def envoyer(self, message: Message) -> None:
        """Lève `EnvoiImpossible` si rien n'est parti, `EnvoiIncertain` si on ne le sait pas."""
        ...


class LecteurCV(Protocol):
    def lire(self, parcours: str) -> ProfilLu:
        """`parcours` est déjà anonymisé ; lève LectureIndisponible si l'IA ne peut pas répondre."""
        ...


class DepotCVs(Protocol):
    """Le fichier du CV, déjà chiffré : le dépôt ne voit jamais le PDF en clair."""

    def garder(self, utilisateur: int, chiffre: bytes, le: datetime) -> None: ...

    def lire(self, utilisateur: int) -> bytes | None: ...

    def supprimer(self, utilisateur: int) -> bool: ...

    def existe(self, utilisateur: int) -> bool: ...

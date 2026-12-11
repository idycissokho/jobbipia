"""Interfaces dont les services ont besoin ; les adaptateurs les implémentent."""

from collections.abc import Mapping, Sequence
from datetime import date, datetime
from typing import Protocol

from jobbip.domaine.comptes import Compte, Criteres, Inscription, Message, NouveauLien, NouvelleSession
from jobbip.domaine.offres import Bilan, OffreActive, OffreVerifiee


class DepotIndisponible(Exception):
    """Les données ne peuvent pas être enregistrées ; le message ne contient aucun secret."""


class EnvoiImpossible(Exception):
    """Le mail n'est pas parti ; le message ne contient ni adresse ni secret."""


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


class DepotComptes(Protocol):
    def inscrire(self, inscription: Inscription, lien: NouveauLien) -> str | None:
        """Crée le compte et son lien ; c'est l'ouverture du lien qui confirme cette inscription.

        Renvoie le prénom à saluer, ou None si cette adresse a déjà reçu trop de liens.
        """
        ...

    def ajouter_lien(self, email: str, lien: NouveauLien) -> str | None:
        """Le prénom à saluer, ou None si l'adresse est inconnue ou a déjà reçu trop de liens."""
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


class Courrier(Protocol):
    def envoyer(self, message: Message) -> None:
        """Lève `EnvoiImpossible` si le mail n'est pas parti."""
        ...

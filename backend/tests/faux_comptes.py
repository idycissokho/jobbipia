"""Faux dépôts et fausse boîte mail, pour tester l'API sans base ni réseau."""

import itertools
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from jobbip.domaine.comptes import Compte, Criteres, Inscription, Message, NouveauLien, NouvelleSession
from jobbip.domaine.offres import OffreActive
from jobbip.domaine.ports import EnvoiImpossible

DEBUT = datetime.fromisoformat("2026-12-11T08:00:00+00:00")


@dataclass
class Horloge:
    maintenant: datetime = DEBUT

    def __call__(self) -> datetime:
        return self.maintenant

    def avancer(self, **duree: int) -> None:
        self.maintenant += timedelta(**duree)


@dataclass
class FauxCourrier:
    en_panne: bool = False
    envoyes: list[Message] = field(default_factory=list)

    def envoyer(self, message: Message) -> None:
        if self.en_panne:
            raise EnvoiImpossible("ConnectionRefusedError")
        self.envoyes.append(message)


@dataclass
class FauxDepot:
    """Un compte par adresse ; garde aussi tout ce qu'on lui a confié, pour le vérifier."""

    comptes: dict[str, Inscription] = field(default_factory=dict)
    liens: dict[str, tuple[str, datetime]] = field(default_factory=dict)
    sessions: dict[str, tuple[int, datetime]] = field(default_factory=dict)
    purges: list[datetime] = field(default_factory=list)
    _ids: "itertools.count[int]" = field(default_factory=itertools.count)

    def inscrire(self, inscription: Inscription, lien: NouveauLien) -> str | None:
        self.comptes.setdefault(inscription.email, inscription)
        return self.ajouter_lien(inscription.email, lien)

    def ajouter_lien(self, email: str, lien: NouveauLien) -> str | None:
        if email not in self.comptes:
            return None
        self.liens[lien.empreinte] = (email, lien.expire_le)
        return self.comptes[email].prenom

    def ouvrir_session(self, empreinte_lien: str, session: NouvelleSession) -> bool:
        _, expire_le = self.liens.pop(empreinte_lien, ("", session.cree_le))
        if expire_le <= session.cree_le:
            return False
        self.sessions[session.empreinte] = (next(self._ids) + 1, session.expire_le)
        return True

    def utilisateur(self, empreinte: str, maintenant: datetime) -> int | None:
        identifiant, expire_le = self.sessions.get(empreinte, (0, maintenant))
        return identifiant if expire_le > maintenant else None

    def fermer_session(self, empreinte: str) -> None:
        self.sessions.pop(empreinte, None)

    def purger(self, maintenant: datetime) -> None:
        self.purges.append(maintenant)


@dataclass
class FauxProfils:
    comptes: dict[int, Compte] = field(default_factory=dict)

    def lire(self, utilisateur: int) -> Compte | None:
        return self.comptes.get(utilisateur)

    def modifier(self, utilisateur: int, criteres: Criteres) -> None:
        self.comptes[utilisateur] = Compte(self.comptes[utilisateur].email, criteres)

    def supprimer(self, utilisateur: int) -> None:
        self.comptes.pop(utilisateur, None)


@dataclass
class FausseVitrine:
    offres: list[OffreActive] = field(default_factory=list)

    def pour_metiers(self, metiers: tuple[str, ...], aujourd_hui: date) -> list[OffreActive]:
        return [o for o in self.offres if set(metiers) & set(o.metiers)]

    def lire(self, offre: int, aujourd_hui: date) -> OffreActive | None:
        return next((o for o in self.offres if o.id == offre), None)

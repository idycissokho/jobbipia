"""Faux dépôts et fausse boîte mail, pour tester l'API sans base ni réseau."""

import itertools
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from uuid import UUID

from jobbip.domaine.bips import Bip, Destinataire
from jobbip.domaine.comptes import Compte, Criteres, Inscription, Message, Mission, NouveauLien, NouvelleSession
from jobbip.domaine.contacts import Canal, NumeroConfirme, Reglages
from jobbip.domaine.offres import OffreActive, OffreSignalee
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
    missions: list[Mission] = field(default_factory=list)
    liens_numero: list[str] = field(default_factory=list)
    _ids: "itertools.count[int]" = field(default_factory=itertools.count)

    def inscrire(self, inscription: Inscription, lien: NouveauLien) -> str | None:
        self.comptes.setdefault(inscription.email, inscription)
        return self.ajouter_lien(inscription.email, lien)

    def creer_avec_numero(self, mission: Mission, session: NouvelleSession) -> int:
        self.missions.append(mission)
        identifiant = next(self._ids) + 1
        self.sessions[session.empreinte] = (identifiant, session.expire_le)
        return identifiant

    def ajouter_lien_numero(self, telephone: str, lien: NouveauLien) -> str | None:
        """Aucun numéro n'est confirmé ici : on note seulement la demande."""
        self.liens_numero.append(telephone)
        return None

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


@dataclass
class FauxContacts:
    """Un seul compte, dont le numéro et le code sont connus ; note les appels."""

    reglages: Reglages | None = None
    appels: list[tuple[str, ...]] = field(default_factory=list)

    def lire(self, utilisateur: int) -> Reglages | None:
        return self.reglages

    def modifier(self, utilisateur: int, canal: Canal, telephone: str | None, actifs: bool, jour: datetime) -> None:
        self.reglages = Reglages(canal, telephone, actifs)

    def confirmer(self, telephone: str, code: str, jour: datetime) -> NumeroConfirme | None:
        self.appels.append(("confirmer", telephone, code))
        if self.reglages and (self.reglages.telephone, self.reglages.code) == (telephone, code):
            return NumeroConfirme("Awa", a_remercier=True)
        return None

    def transferer(self, telephone: str, jour: datetime) -> NumeroConfirme | None:
        self.appels.append(("transferer", telephone))
        return None

    def arreter(self, cle: UUID, jour: datetime) -> None:
        self.appels.append(("arreter", str(cle)))

    def arreter_numero(self, telephone: str, jour: datetime) -> None:
        self.appels.append(("arreter_numero", telephone))


@dataclass
class FauxEnvois:
    """Comme la base : un envoi par personne et par jour."""

    personnes: list[Destinataire] = field(default_factory=list)
    lignes: dict[tuple[int, date], tuple[int, Canal, int]] = field(default_factory=dict)
    confirmes: dict[tuple[int, date], datetime] = field(default_factory=dict)

    def destinataires(self, jour: date, heure: int) -> list[Destinataire]:
        return [p for p in self.personnes if (p.id, jour) not in self.lignes and p.heure_bip <= heure]

    def destinataire(self, utilisateur: int) -> Destinataire | None:
        return next((p for p in self.personnes if p.id == utilisateur), None)

    def a_eviter(self, utilisateur: int) -> set[int]:
        return {offre for (qui, _), (offre, _, _) in self.lignes.items() if qui == utilisateur}

    def reserver(self, utilisateur: int, offre: int, jour: date, canal: Canal, score: int) -> bool:
        if (utilisateur, jour) in self.lignes:
            return False
        self.lignes[utilisateur, jour] = (offre, canal, score)
        return True

    def confirmer(self, utilisateur: int, jour: date, envoye_le: datetime) -> None:
        self.confirmes[utilisateur, jour] = envoye_le

    def annuler(self, utilisateur: int, jour: date) -> None:
        self.lignes.pop((utilisateur, jour), None)


@dataclass
class FauxCanal:
    erreurs: list[Exception | None] = field(default_factory=list)  # une par envoi, dans l'ordre
    recus: list[Bip] = field(default_factory=list)

    def envoyer(self, bip: Bip) -> None:
        erreur = self.erreurs.pop(0) if self.erreurs else None
        if erreur:
            raise erreur
        self.recus.append(bip)


@dataclass
class FauxSignalements:
    offres: list[OffreSignalee] = field(default_factory=list)

    def signaler(self, utilisateur: int, offre: int) -> None:
        raise NotImplementedError

    def lister(self) -> list[OffreSignalee]:
        return self.offres

    def effacer(self, offre: int) -> int:
        avant = len(self.offres)
        self.offres = [o for o in self.offres if o.id != offre]
        return avant - len(self.offres)


@dataclass
class FausseMessagerie:
    envoyes: list[tuple[str, str]] = field(default_factory=list)

    def envoyer_texte(self, telephone: str, texte: str) -> None:
        self.envoyes.append((telephone, texte))

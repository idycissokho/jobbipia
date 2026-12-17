"""Comptes, liens de connexion et sessions dans PostgreSQL."""

import secrets
from dataclasses import asdict
from datetime import datetime, timedelta
from typing import Any, cast

from sqlalchemy import Connection, Engine, Table, delete, exists, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert

from jobbip.domaine.comptes import (
    JOURS_POUR_CONFIRMER,
    LIENS_PAR_HEURE,
    Inscription,
    Mission,
    NouveauLien,
    NouvelleSession,
)
from jobbip.persistance.contacts import PROFILS, UTILISATEURS, ecrire_numero
from jobbip.persistance.depots import pannes_traduites
from jobbip.persistance.tables import LienConnexionTable, SessionTable

LIENS = cast(Table, LienConnexionTable.__table__)
SESSIONS = cast(Table, SessionTable.__table__)
UNE_HEURE = timedelta(hours=1)


def _en_json(inscription: Inscription) -> dict[str, Any]:
    return {**asdict(inscription), "consentement_le": inscription.consentement_le.isoformat()}


def _depuis_json(valeurs: dict[str, Any]) -> Inscription:
    return Inscription(
        **{
            **valeurs,
            "metiers": tuple(valeurs["metiers"]),
            "consentement_le": datetime.fromisoformat(valeurs["consentement_le"]),
        }
    )


class DepotComptesSQL:
    def __init__(self, moteur: Engine) -> None:
        self._moteur = moteur

    def inscrire(self, inscription: Inscription, lien: NouveauLien) -> str | None:
        """Crée le compte s'il n'existe pas. Sinon, l'inscription attend dans le lien que la personne clique."""
        compte = insert(UTILISATEURS).values(
            prenom=inscription.prenom,
            email=inscription.email,
            consentement_le=inscription.consentement_le,
            cree_le=lien.cree_le,
        )
        compte = compte.on_conflict_do_nothing(index_elements=[func.lower(UTILISATEURS.c.email)])
        with pannes_traduites(), self._moteur.begin() as connexion:
            identifiant = connexion.scalar(compte.returning(UTILISATEURS.c.id))
            if identifiant is not None:
                self._ecrire_profil(connexion, identifiant, inscription)
            return self._ajouter_lien(connexion, inscription.email, lien, inscription)

    def creer_avec_numero(self, mission: Mission, session: NouvelleSession) -> int:
        """Plusieurs comptes peuvent attendre le même numéro : seul celui qui reçoit son code le gardera."""
        with pannes_traduites(), self._moteur.begin() as connexion:
            identifiant = connexion.scalar(
                insert(UTILISATEURS)
                .values(
                    prenom=mission.prenom,
                    telephone=mission.telephone,
                    code_telephone=secrets.token_hex(4),
                    consentement_le=mission.consentement_le,
                    cree_le=session.cree_le,
                )
                .returning(UTILISATEURS.c.id)
            )
            connexion.execute(
                insert(PROFILS).values(
                    utilisateur_id=identifiant,
                    metiers=list(mission.metiers),
                    ville=mission.ville,
                    partout=mission.partout,
                    contrats=list(mission.contrats),
                    annees=mission.annees,
                    diplome=mission.diplome,
                    seuil=mission.seuil,
                    heure_bip=mission.heure_bip,
                    canal="whatsapp",
                )
            )
            self._inserer_session(connexion, identifiant, session)
        return int(identifiant)

    def ajouter_lien_numero(self, telephone: str, lien: NouveauLien) -> str | None:
        u = UTILISATEURS.c
        with pannes_traduites(), self._moteur.begin() as connexion:
            # l'index unique garantit un seul compte par numéro confirmé
            requete = select(u.id, u.prenom).where(u.telephone == telephone, u.telephone_confirme_le.is_not(None))
            compte = connexion.execute(requete.with_for_update()).first()
            if compte is None or self._trop_de_liens(connexion, compte.id, lien):
                return None
            connexion.execute(
                insert(LIENS).values(
                    empreinte=lien.empreinte, utilisateur_id=compte.id, cree_le=lien.cree_le, expire_le=lien.expire_le
                )
            )
            return str(compte.prenom or "")

    @staticmethod
    def _trop_de_liens(connexion: Connection, identifiant: int, lien: NouveauLien) -> bool:
        n = LIENS.c
        recents = select(func.count()).where(n.utilisateur_id == identifiant, n.cree_le > lien.cree_le - UNE_HEURE)
        return (connexion.scalar(recents) or 0) >= LIENS_PAR_HEURE

    @staticmethod
    def _inserer_session(connexion: Connection, identifiant: int, session: NouvelleSession) -> None:
        connexion.execute(
            insert(SESSIONS).values(
                empreinte=session.empreinte,
                utilisateur_id=identifiant,
                cree_le=session.cree_le,
                expire_le=session.expire_le,
            )
        )

    @staticmethod
    def _ecrire_profil(connexion: Connection, identifiant: int, inscription: Inscription) -> None:
        valeurs = {
            "metiers": list(inscription.metiers),
            "ville": inscription.ville,
            "partout": inscription.partout,
            "contrats": list(inscription.contrats),
            "annees": inscription.annees,
            "diplome": inscription.diplome,
            "canal": inscription.canal,
        }
        profil = insert(PROFILS).values(utilisateur_id=identifiant, **valeurs)
        connexion.execute(profil.on_conflict_do_update(index_elements=["utilisateur_id"], set_=valeurs))
        ecrire_numero(connexion, identifiant, inscription.telephone)

    def ajouter_lien(self, email: str, lien: NouveauLien) -> str | None:
        with pannes_traduites(), self._moteur.begin() as connexion:
            return self._ajouter_lien(connexion, email, lien)

    @staticmethod
    def _ajouter_lien(
        connexion: Connection, email: str, lien: NouveauLien, inscription: Inscription | None = None
    ) -> str | None:
        u = UTILISATEURS.c
        # le compte est verrouillé : des demandes simultanées ne dépassent pas la limite
        requete = select(u.id, u.prenom, u.confirme_le).where(func.lower(u.email) == email).with_for_update()
        compte = connexion.execute(requete).first()
        if compte is None or DepotComptesSQL._trop_de_liens(connexion, compte.id, lien):
            return None
        if compte.confirme_le:  # un compte confirmé n'appartient plus au formulaire public
            inscription = None
        connexion.execute(
            insert(LIENS).values(
                empreinte=lien.empreinte,
                utilisateur_id=compte.id,
                cree_le=lien.cree_le,
                expire_le=lien.expire_le,
                inscription=_en_json(inscription) if inscription else None,
            )
        )
        return inscription.prenom if inscription else str(compte.prenom)

    def ouvrir_session(self, empreinte_lien: str, session: NouvelleSession) -> bool:
        n, u = LIENS.c, UTILISATEURS.c
        # une seule requête vérifie et utilise le lien : deux clics simultanés ne passent pas tous les deux
        utiliser = (
            update(LIENS)
            .where(n.empreinte == empreinte_lien, n.utilise_le.is_(None), n.expire_le > session.cree_le)
            .values(utilise_le=session.cree_le)
            .returning(n.utilisateur_id, n.inscription)
        )
        with pannes_traduites(), self._moteur.begin() as connexion:
            lien = connexion.execute(utiliser).first()
            if lien is None:
                return False
            identifiant = lien.utilisateur_id
            confirmer = update(UTILISATEURS).where(u.id == identifiant, u.confirme_le.is_(None))
            valeurs: dict[str, object] = {"confirme_le": session.cree_le}
            inscription = _depuis_json(lien.inscription) if lien.inscription else None
            if inscription:
                valeurs |= {"prenom": inscription.prenom, "consentement_le": inscription.consentement_le}
            if connexion.execute(confirmer.values(valeurs)).rowcount and inscription:
                self._ecrire_profil(connexion, identifiant, inscription)
            # les autres liens envoyés ne servent plus ; les lignes restent, vides, pour compter les envois
            connexion.execute(
                update(LIENS)
                .where(n.utilisateur_id == identifiant)
                .values(utilise_le=func.coalesce(n.utilise_le, session.cree_le), inscription=None)
            )
            self._inserer_session(connexion, identifiant, session)
        return True

    def utilisateur(self, empreinte: str, maintenant: datetime) -> int | None:
        s = SESSIONS.c
        requete = select(s.utilisateur_id).where(s.empreinte == empreinte, s.expire_le > maintenant)
        with pannes_traduites(), self._moteur.connect() as connexion:
            return cast("int | None", connexion.scalar(requete))

    def fermer_session(self, empreinte: str) -> None:
        with pannes_traduites(), self._moteur.begin() as connexion:
            connexion.execute(delete(SESSIONS).where(SESSIONS.c.empreinte == empreinte))

    def purger(self, maintenant: datetime) -> None:
        u, n = UTILISATEURS.c, LIENS.c
        limite = maintenant - timedelta(days=JOURS_POUR_CONFIRMER)
        with pannes_traduites(), self._moteur.begin() as connexion:
            en_attente = exists().where(n.utilisateur_id == u.id, n.expire_le > maintenant)
            connexion.execute(delete(UTILISATEURS).where(u.confirme_le.is_(None), u.cree_le < limite, ~en_attente))
            connexion.execute(
                delete(LIENS).where(
                    n.cree_le <= maintenant - UNE_HEURE, or_(n.expire_le <= maintenant, n.utilise_le.is_not(None))
                )
            )
            connexion.execute(delete(SESSIONS).where(SESSIONS.c.expire_le <= maintenant))

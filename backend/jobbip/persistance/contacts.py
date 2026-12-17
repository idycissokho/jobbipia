"""Numéros, arrêts et envois de bips dans PostgreSQL."""

import secrets
from datetime import date, datetime
from typing import Any, cast
from uuid import UUID

from sqlalchemy import ColumnElement, Connection, Engine, Table, delete, exists, func, or_, select, union, update
from sqlalchemy.dialects.postgresql import insert

from jobbip.domaine.bips import Destinataire
from jobbip.domaine.contacts import DELAI_POUR_OUI, Canal, DejaRelie, NumeroConfirme, Reglages
from jobbip.persistance.depots import pannes_traduites
from jobbip.persistance.signalements import SIGNALEMENTS
from jobbip.persistance.tables import EnvoiTable, ProfilTable, UtilisateurTable

UTILISATEURS = cast(Table, UtilisateurTable.__table__)
PROFILS = cast(Table, ProfilTable.__table__)
ENVOIS = cast(Table, EnvoiTable.__table__)


def ecrire_numero(connexion: Connection, utilisateur: int, telephone: str | None) -> None:
    """Un numéro déjà confirmé le reste ; un nouveau reçoit un nouveau code."""
    u = UTILISATEURS.c
    connexion.execute(
        update(UTILISATEURS)
        .where(u.id == utilisateur, u.telephone.is_distinct_from(telephone))
        .values(
            telephone=telephone,
            telephone_confirme_le=None,
            code_telephone=secrets.token_hex(4) if telephone else None,
        )
    )


class DepotContactsSQL:
    def __init__(self, moteur: Engine) -> None:
        self._moteur = moteur

    def lire(self, utilisateur: int) -> Reglages | None:
        u, p = UTILISATEURS.c, PROFILS.c
        requete = (
            select(p.canal, u.email, u.telephone, u.telephone_confirme_le, u.code_telephone, u.bips_arretes_le)
            .join_from(UTILISATEURS, PROFILS, p.utilisateur_id == u.id)
            .where(u.id == utilisateur)
        )
        with pannes_traduites(), self._moteur.connect() as connexion:
            ligne = connexion.execute(requete).first()
        if ligne is None:
            return None
        return Reglages(
            canal=ligne.canal,
            telephone=ligne.telephone,
            actifs=ligne.bips_arretes_le is None,
            telephone_confirme=ligne.telephone_confirme_le is not None,
            code=ligne.code_telephone,
            a_un_mail=ligne.email is not None,
        )

    def modifier(self, utilisateur: int, canal: Canal, telephone: str | None, actifs: bool, jour: datetime) -> None:
        u = UTILISATEURS.c
        arret = None if actifs else func.coalesce(u.bips_arretes_le, jour)
        with pannes_traduites(), self._moteur.begin() as connexion:
            connexion.execute(update(UTILISATEURS).where(u.id == utilisateur).values(bips_arretes_le=arret))
            ecrire_numero(connexion, utilisateur, telephone)
            connexion.execute(update(PROFILS).where(PROFILS.c.utilisateur_id == utilisateur).values(canal=canal))

    def confirmer(self, telephone: str, code: str, jour: datetime) -> NumeroConfirme | DejaRelie | None:
        u = UTILISATEURS.c
        with pannes_traduites(), self._moteur.begin() as connexion:
            # Un mail non confirmé peut être celui d'un autre : le numéro seul n'ouvre pas ce compte-là.
            moi = self._compte(
                connexion,
                telephone,
                u.code_telephone == code,
                or_(u.confirme_le.is_not(None), u.email.is_(None)),
            )
            if moi is None:
                return None
            deja = exists().where(u.telephone == telephone, u.id != moi.id, u.telephone_confirme_le.is_not(None))
            if moi.telephone_confirme_le is None and connexion.scalar(select(deja)):
                # le code a pu être envoyé par quelqu'un qu'on a trompé : on attend son OUI
                connexion.execute(update(UTILISATEURS).where(u.id == moi.id).values(transfert_demande_le=jour))
                return DejaRelie()
            return self._attribuer(connexion, moi, telephone, jour)

    def transferer(self, telephone: str, jour: datetime) -> NumeroConfirme | None:
        u = UTILISATEURS.c
        with pannes_traduites(), self._moteur.begin() as connexion:
            moi = self._compte(
                connexion,
                telephone,
                u.transfert_demande_le > jour - DELAI_POUR_OUI,
                u.transfert_demande_le <= jour,
                or_(u.confirme_le.is_not(None), u.email.is_(None)),
            )
            if moi is None:
                return None
            return self._attribuer(connexion, moi, telephone, jour)

    @staticmethod
    def _compte(connexion: Connection, telephone: str, *conditions: ColumnElement[bool]) -> Any:
        """Le compte qui attend ce numéro, verrouillé ; le plus récent s'il y a plusieurs demandes de transfert."""
        u, p = UTILISATEURS.c, PROFILS.c
        # sans cela, deux confirmations simultanées du même numéro se heurteraient à l'index unique
        connexion.execute(select(func.pg_advisory_xact_lock(func.hashtext(telephone))))
        # ligne gardée : changer de numéro au même instant ne doit pas confirmer le nouveau
        return connexion.execute(
            select(u.id, u.prenom, u.telephone_confirme_le, u.bips_arretes_le, p.canal)
            .join_from(UTILISATEURS, PROFILS, p.utilisateur_id == u.id)
            .where(u.telephone == telephone, *conditions)
            .order_by(u.transfert_demande_le.desc().nulls_last())
            .limit(1)
            .with_for_update(of=UTILISATEURS)
        ).first()

    @staticmethod
    def _attribuer(connexion: Connection, moi: Any, telephone: str, jour: datetime) -> NumeroConfirme:
        """Le dernier à prouver garde le numéro ; un autre compte sans mail ne serait plus joignable : effacé."""
        u = UTILISATEURS.c
        autres = (u.telephone == telephone, u.id != moi.id)
        connexion.execute(delete(UTILISATEURS).where(*autres, u.email.is_(None)))
        sans_numero = {"telephone": None, "telephone_confirme_le": None, "code_telephone": None}
        connexion.execute(update(UTILISATEURS).where(*autres).values(sans_numero))
        connexion.execute(
            update(UTILISATEURS)
            .where(u.id == moi.id)
            .values(
                telephone_confirme_le=func.coalesce(u.telephone_confirme_le, jour),
                confirme_le=func.coalesce(u.confirme_le, jour),
                transfert_demande_le=None,
            )
        )
        nouveau = moi.telephone_confirme_le is None and moi.bips_arretes_le is None and moi.canal == "whatsapp"
        return NumeroConfirme(moi.prenom, a_remercier=nouveau)

    def arreter(self, cle: UUID, jour: datetime) -> None:
        self._arreter(UTILISATEURS.c.cle_arret == cle, jour)

    def arreter_numero(self, telephone: str, jour: datetime) -> None:
        self._arreter(UTILISATEURS.c.telephone == telephone, jour)

    def _arreter(self, qui: Any, jour: datetime) -> None:
        arret = func.coalesce(UTILISATEURS.c.bips_arretes_le, jour)
        with pannes_traduites(), self._moteur.begin() as connexion:
            connexion.execute(update(UTILISATEURS).where(qui).values(bips_arretes_le=arret))


class DepotEnvoisSQL:
    def __init__(self, moteur: Engine, signalements_max: int = 3) -> None:
        self._moteur = moteur
        self._signalements_max = signalements_max

    def destinataires(self, jour: date, heure: int) -> list[Destinataire]:
        u, e = UTILISATEURS.c, ENVOIS.c
        deja = exists().where(e.utilisateur_id == u.id, e.jour == jour)
        heure_passee = PROFILS.c.heure_bip <= heure
        # au hasard : quelques adresses mortes ne doivent pas bloquer toujours les mêmes personnes
        return self._personnes(u.bips_arretes_le.is_(None), ~deja, heure_passee, ordre=func.random())

    def destinataire(self, utilisateur: int) -> Destinataire | None:
        return next(iter(self._personnes(UTILISATEURS.c.id == utilisateur)), None)

    def _personnes(self, *conditions: ColumnElement[bool], ordre: Any = None) -> list[Destinataire]:
        u, p = UTILISATEURS.c, PROFILS.c
        joignable = or_(u.email.is_not(None), u.telephone_confirme_le.is_not(None))
        requete = (
            select(
                u.id,
                u.prenom,
                u.email,
                p.canal,
                u.telephone,
                u.telephone_confirme_le,
                p.seuil,
                u.cle_arret,
                p.heure_bip,
            )
            .join_from(UTILISATEURS, PROFILS, p.utilisateur_id == u.id)
            .where(u.confirme_le.is_not(None), joignable, *conditions)
            .order_by(ordre)
        )
        with pannes_traduites(), self._moteur.connect() as connexion:
            return [
                Destinataire(
                    id=x.id,
                    prenom=x.prenom,
                    email=x.email,
                    canal=x.canal,
                    telephone=x.telephone if x.telephone_confirme_le else None,
                    seuil=x.seuil,
                    cle_arret=x.cle_arret,
                    heure_bip=x.heure_bip,
                )
                for x in connexion.execute(requete)
            ]

    def a_eviter(self, utilisateur: int) -> set[int]:
        e, s = ENVOIS.c, SIGNALEMENTS.c
        recues = select(e.offre_id).where(e.utilisateur_id == utilisateur)
        louche = or_(func.count() >= self._signalements_max, func.bool_or(s.utilisateur_id == utilisateur))
        signalees = select(s.offre_id).group_by(s.offre_id).having(louche)
        with pannes_traduites(), self._moteur.connect() as connexion:
            return set(connexion.scalars(union(recues, signalees)))

    def reserver(self, utilisateur: int, offre: int, jour: date, canal: Canal, score: int) -> bool:
        requete = (
            insert(ENVOIS)
            .values(utilisateur_id=utilisateur, offre_id=offre, jour=jour, canal=canal, score=score)
            .on_conflict_do_nothing(index_elements=["utilisateur_id", "jour"])
        )
        with pannes_traduites(), self._moteur.begin() as connexion:
            return connexion.scalar(requete.returning(ENVOIS.c.id)) is not None

    def confirmer(self, utilisateur: int, jour: date, envoye_le: datetime) -> None:
        e = ENVOIS.c
        with pannes_traduites(), self._moteur.begin() as connexion:
            connexion.execute(
                update(ENVOIS).where(e.utilisateur_id == utilisateur, e.jour == jour).values(envoye_le=envoye_le)
            )

    def annuler(self, utilisateur: int, jour: date) -> None:
        e = ENVOIS.c
        with pannes_traduites(), self._moteur.begin() as connexion:
            connexion.execute(
                delete(ENVOIS).where(e.utilisateur_id == utilisateur, e.jour == jour, e.envoye_le.is_(None))
            )

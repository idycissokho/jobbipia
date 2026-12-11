"""Offres louches signalées par les utilisateurs."""

from typing import cast

from sqlalchemy import Engine, Table, delete, func, select
from sqlalchemy.dialects.postgresql import insert

from jobbip.domaine.offres import OffreSignalee
from jobbip.persistance.depots import OFFRES, pannes_traduites
from jobbip.persistance.tables import SignalementTable

SIGNALEMENTS = cast(Table, SignalementTable.__table__)


class DepotSignalementsSQL:
    def __init__(self, moteur: Engine) -> None:
        self._moteur = moteur

    def signaler(self, utilisateur: int, offre: int) -> None:
        with pannes_traduites(), self._moteur.begin() as connexion:
            connexion.execute(
                insert(SIGNALEMENTS).values(utilisateur_id=utilisateur, offre_id=offre).on_conflict_do_nothing()
            )

    def lister(self) -> list[OffreSignalee]:
        o, nombre = OFFRES.c, func.count().label("nombre")
        requete = (
            select(o.id, o.titre, o.entreprise, o.lien, nombre)
            .join_from(SIGNALEMENTS, OFFRES, SIGNALEMENTS.c.offre_id == o.id)
            .where(o.active)
            .group_by(o.id)
            .order_by(nombre.desc(), o.id)
        )
        with pannes_traduites(), self._moteur.connect() as connexion:
            return [OffreSignalee(**x) for x in connexion.execute(requete).mappings()]

    def effacer(self, offre: int) -> int:
        with pannes_traduites(), self._moteur.begin() as connexion:
            return connexion.execute(delete(SIGNALEMENTS).where(SIGNALEMENTS.c.offre_id == offre)).rowcount

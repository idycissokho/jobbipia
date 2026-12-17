"""« Relancer Aïda » dans PostgreSQL : la contrainte unique (personne, jour) tranche entre deux clics."""

from datetime import date, datetime
from typing import cast

from sqlalchemy import Engine, Table, exists, select
from sqlalchemy.dialects.postgresql import insert

from jobbip.persistance.depots import pannes_traduites
from jobbip.persistance.tables import RelanceTable

RELANCES = cast(Table, RelanceTable.__table__)


class DepotRelancesSQL:
    def __init__(self, moteur: Engine) -> None:
        self._moteur = moteur

    def noter(self, utilisateur: int, jour: date, le: datetime) -> bool:
        ajout = (
            insert(RELANCES)
            .values(utilisateur_id=utilisateur, jour=jour, faite_le=le)
            .on_conflict_do_nothing(index_elements=["utilisateur_id", "jour"])
            .returning(RELANCES.c.id)
        )
        with pannes_traduites(), self._moteur.begin() as connexion:
            return connexion.execute(ajout).first() is not None

    def faite(self, utilisateur: int, jour: date) -> bool:
        r = RELANCES.c
        with pannes_traduites(), self._moteur.connect() as connexion:
            return bool(connexion.scalar(select(exists().where(r.utilisateur_id == utilisateur, r.jour == jour))))

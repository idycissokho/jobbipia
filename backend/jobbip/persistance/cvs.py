"""Le fichier du CV dans PostgreSQL, déjà chiffré : un par personne, remplacé s'il en envoie un autre."""

from datetime import datetime
from typing import cast

from sqlalchemy import Engine, Table, delete, exists, select
from sqlalchemy.dialects.postgresql import insert

from jobbip.persistance.depots import pannes_traduites
from jobbip.persistance.tables import CvTable

CVS = cast(Table, CvTable.__table__)


class DepotCVsSQL:
    def __init__(self, moteur: Engine) -> None:
        self._moteur = moteur

    def garder(self, utilisateur: int, chiffre: bytes, le: datetime) -> None:
        ajout = insert(CVS).values(utilisateur_id=utilisateur, chiffre=chiffre, garde_le=le)
        remplacement = ajout.on_conflict_do_update(
            index_elements=["utilisateur_id"], set_={"chiffre": chiffre, "garde_le": le}
        )
        with pannes_traduites(), self._moteur.begin() as connexion:
            connexion.execute(remplacement)

    def lire(self, utilisateur: int) -> bytes | None:
        with pannes_traduites(), self._moteur.connect() as connexion:
            chiffre = connexion.scalar(select(CVS.c.chiffre).where(CVS.c.utilisateur_id == utilisateur))
        return None if chiffre is None else bytes(chiffre)

    def supprimer(self, utilisateur: int) -> bool:
        with pannes_traduites(), self._moteur.begin() as connexion:
            return connexion.execute(delete(CVS).where(CVS.c.utilisateur_id == utilisateur)).rowcount > 0

    def existe(self, utilisateur: int) -> bool:
        with pannes_traduites(), self._moteur.connect() as connexion:
            return bool(connexion.scalar(select(exists().where(CVS.c.utilisateur_id == utilisateur))))

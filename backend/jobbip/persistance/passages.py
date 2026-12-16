"""Les passages de la chaîne dans PostgreSQL."""

from dataclasses import asdict
from typing import cast

from sqlalchemy import Engine, Table, insert, select

from jobbip.domaine.passages import BilanSite, Passage
from jobbip.persistance.depots import pannes_traduites
from jobbip.persistance.tables import PassageTable

PASSAGES = cast(Table, PassageTable.__table__)


class DepotPassagesSQL:
    def __init__(self, moteur: Engine) -> None:
        self._moteur = moteur

    def enregistrer(self, passage: Passage) -> None:
        ligne = {
            "debut": passage.debut,
            "fin": passage.fin,
            "avec_collecte": passage.avec_collecte,
            "sites": [asdict(s) for s in passage.sites],
            "raisons": [[raison, nombre] for raison, nombre in passage.raisons],
        }
        with pannes_traduites(), self._moteur.begin() as connexion:
            connexion.execute(insert(PASSAGES).values(ligne))

    def dernier(self) -> Passage | None:
        p = PASSAGES.c
        requete = select(p.debut, p.fin, p.avec_collecte, p.sites, p.raisons).order_by(p.debut.desc(), p.id.desc())
        with pannes_traduites(), self._moteur.connect() as connexion:
            ligne = connexion.execute(requete.limit(1)).mappings().first()
        if ligne is None:
            return None
        return Passage(
            debut=ligne["debut"],
            fin=ligne["fin"],
            avec_collecte=ligne["avec_collecte"],
            sites=tuple(BilanSite(**s) for s in ligne["sites"]),
            raisons=tuple((str(r), int(n)) for r, n in ligne["raisons"]),
        )

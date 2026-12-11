"""Offres à montrer, lues dans PostgreSQL."""

from dataclasses import fields
from datetime import date
from typing import Any

from sqlalchemy import ColumnElement, Engine, RowMapping, Select, Text, and_, func, literal, select
from sqlalchemy.dialects.postgresql import ARRAY

from jobbip.domaine.offres import OffreActive
from jobbip.persistance.depots import OFFRES, pannes_traduites

COLONNES = [OFFRES.c[f.name] for f in fields(OffreActive)]
ID_MAX = 2**63 - 1


def _visible(aujourd_hui: date) -> ColumnElement[bool]:
    """La date du site (`retrait_prevu_le`) cache l'offre, mais ne sort jamais d'ici."""
    o = OFFRES.c
    return and_(
        o.active,
        func.coalesce(o.date_limite, aujourd_hui) >= aujourd_hui,
        func.coalesce(o.retrait_prevu_le, aujourd_hui) >= aujourd_hui,
    )


def _offre(ligne: RowMapping) -> OffreActive:
    return OffreActive(**{**ligne, "metiers": tuple(ligne["metiers"])})


class VitrineSQL:
    def __init__(self, moteur: Engine) -> None:
        self._moteur = moteur

    def pour_metiers(self, metiers: tuple[str, ...], aujourd_hui: date) -> list[OffreActive]:
        voulus = literal(list(metiers), ARRAY(Text))
        return self._lire(select(*COLONNES).where(_visible(aujourd_hui), OFFRES.c.metiers.op("&&")(voulus)))

    def lire(self, offre: int, aujourd_hui: date) -> OffreActive | None:
        if not 0 < offre <= ID_MAX:
            return None
        return next(iter(self._lire(select(*COLONNES).where(_visible(aujourd_hui), OFFRES.c.id == offre))), None)

    def _lire(self, requete: Select[Any]) -> list[OffreActive]:
        with pannes_traduites(), self._moteur.connect() as connexion:
            return [_offre(ligne) for ligne in connexion.execute(requete).mappings()]

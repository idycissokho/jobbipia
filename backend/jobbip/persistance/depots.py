"""Dépôts PostgreSQL : convertissent entre tables et objets du domaine."""

from collections.abc import Sequence
from dataclasses import asdict, fields
from typing import Any, cast

from sqlalchemy import Engine, Table, Text, all_, func, literal, or_, select, update
from sqlalchemy.dialects.postgresql import ARRAY, insert
from sqlalchemy.exc import SQLAlchemyError

from jobbip.domaine.offres import Bilan, OffreVerifiee
from jobbip.domaine.ports import DepotIndisponible
from jobbip.persistance.tables import OffreTable

OFFRES = cast(Table, OffreTable.__table__)
CHAMPS = [f.name for f in fields(OffreVerifiee)]


def _ligne(offre: OffreVerifiee) -> dict[str, Any]:
    """PostgreSQL refuse le caractère nul, qu'une page web peut contenir."""
    ligne = {c: v.replace("\x00", "") if isinstance(v, str) else v for c, v in asdict(offre).items()}
    return {**ligne, "metiers": list(offre.metiers), "active": True}


class DepotOffresSQL:
    def __init__(self, moteur: Engine) -> None:
        self._moteur = moteur

    def synchroniser(self, offres: Sequence[OffreVerifiee]) -> Bilan:
        """Rend ces offres actives et désactive toutes les autres, en une seule transaction."""
        try:
            return self._synchroniser([_ligne(o) for o in offres])
        except SQLAlchemyError as erreur:
            cause = str(getattr(erreur, "orig", None) or type(erreur).__name__).splitlines()
            raise DepotIndisponible(cause[0] if cause else type(erreur).__name__) from None

    def _synchroniser(self, lignes: list[dict[str, Any]]) -> Bilan:
        ajout = insert(OFFRES)
        suivis = [c for c in [*CHAMPS, "active"] if c != "lien"]
        ajout = ajout.on_conflict_do_update(
            index_elements=["lien"],
            set_={**{c: ajout.excluded[c] for c in suivis}, "modifiee_le": func.now()},
            # une offre identique n'est pas réécrite : relancer ne change rien
            where=or_(*(OFFRES.c[c].is_distinct_from(ajout.excluded[c]) for c in suivis)),
        )
        # un seul paramètre, quel que soit le nombre d'offres
        gardees = all_(literal([x["lien"] for x in lignes], ARRAY(Text)))
        with self._moteur.begin() as connexion:
            avant = connexion.scalar(select(func.count()).select_from(OFFRES)) or 0
            touchees = len(connexion.execute(ajout.returning(OFFRES.c.id), lignes).all()) if lignes else 0
            ajoutees = (connexion.scalar(select(func.count()).select_from(OFFRES)) or 0) - avant
            retrait = (
                update(OFFRES)
                .where(OFFRES.c.active, OFFRES.c.lien != gardees)
                .values(active=False, modifiee_le=func.now())
            )
            desactivees = connexion.execute(retrait).rowcount
        return Bilan(ajoutees, touchees - ajoutees, desactivees)

    def actives(self) -> list[OffreVerifiee]:
        with self._moteur.connect() as connexion:
            lignes = connexion.execute(select(*(OFFRES.c[c] for c in CHAMPS)).where(OFFRES.c.active)).mappings()
            return [OffreVerifiee(**{**ligne, "metiers": tuple(ligne["metiers"])}) for ligne in lignes]

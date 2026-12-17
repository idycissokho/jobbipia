"""Dépôts PostgreSQL : convertissent entre tables et objets du domaine."""

from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import asdict, fields
from typing import Any, cast

from sqlalchemy import Engine, Table, Text, all_, delete, func, literal, or_, select, true, update
from sqlalchemy.dialects.postgresql import ARRAY, insert
from sqlalchemy.exc import SQLAlchemyError

from jobbip.domaine.expressions import ExpressionRefusee
from jobbip.domaine.offres import Bilan, OffreVerifiee
from jobbip.domaine.ports import DepotIndisponible
from jobbip.persistance.tables import ExpressionTable, OffreTable

OFFRES = cast(Table, OffreTable.__table__)
EXPRESSIONS = cast(Table, ExpressionTable.__table__)
CHAMPS = [f.name for f in fields(OffreVerifiee)]


@contextmanager
def pannes_traduites() -> Iterator[None]:
    """Une erreur de la base devient `DepotIndisponible`, sans les valeurs envoyées."""
    try:
        yield
    except SQLAlchemyError as erreur:
        cause = str(getattr(erreur, "orig", None) or type(erreur).__name__).splitlines()
        raise DepotIndisponible(cause[0] if cause else type(erreur).__name__) from None


def _ligne(offre: OffreVerifiee) -> dict[str, Any]:
    """PostgreSQL refuse le caractère nul, qu'une page web peut contenir."""
    ligne = {c: v.replace("\x00", "") if isinstance(v, str) else v for c, v in asdict(offre).items()}
    return {**ligne, "metiers": list(offre.metiers), "active": True}


class DepotOffresSQL:
    def __init__(self, moteur: Engine) -> None:
        self._moteur = moteur

    def synchroniser(self, offres: Sequence[OffreVerifiee]) -> Bilan:
        """Rend ces offres actives et désactive toutes les autres, en une seule transaction."""
        with pannes_traduites():
            return self._synchroniser([_ligne(o) for o in offres])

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


class DepotExpressionsSQL:
    def __init__(self, moteur: Engine) -> None:
        self._moteur = moteur

    def completer(self, code: Mapping[str, str]) -> dict[str, str]:
        """Les expressions « code » suivent le code ; celles d'Idy ne sont ni effacées ni remplacées."""
        e = EXPRESSIONS.c
        ajout = insert(EXPRESSIONS)
        ajout = ajout.on_conflict_do_update(
            index_elements=["expression"],
            set_={"metier": ajout.excluded.metier, "origine": "code", "validee": True},
            where=(e.origine != "manuel") & or_(e.metier != ajout.excluded.metier, e.origine != "code"),
        )
        retirees = delete(EXPRESSIONS).where(
            e.origine == "code", e.expression != all_(literal(list(code), ARRAY(Text)))
        )
        lignes = [{"expression": x, "metier": m, "origine": "code", "validee": True} for x, m in code.items()]
        ajoutees = select(e.expression, e.metier).where(e.validee == true(), e.origine != "code").order_by(e.id)
        with pannes_traduites(), self._moteur.begin() as connexion:
            connexion.execute(retirees)
            if lignes:
                connexion.execute(ajout, lignes)
            # l'ordre du code est gardé : il décide du métier principal quand deux expressions ont la même longueur
            return {**code, **{x.expression: x.metier for x in connexion.execute(ajoutees)}}

    def validees(self) -> dict[str, str]:
        e = EXPRESSIONS.c
        requete = select(e.expression, e.metier).where(e.validee == true(), e.origine != "code").order_by(e.id)
        with pannes_traduites(), self._moteur.connect() as connexion:
            return {x.expression: x.metier for x in connexion.execute(requete)}

    def ajouter(self, expression: str, metier: str) -> None:
        """Une proposition de Groq peut être validée ainsi ; une expression déjà en service est refusée."""
        ajout = insert(EXPRESSIONS).values(expression=expression, metier=metier, origine="manuel", validee=True)
        ajout = ajout.on_conflict_do_update(
            index_elements=["expression"],
            set_={"metier": metier, "origine": "manuel", "validee": True},
            where=EXPRESSIONS.c.validee.is_(False),
        )
        with pannes_traduites(), self._moteur.begin() as connexion:
            ajoutee = connexion.execute(ajout.returning(EXPRESSIONS.c.id)).first()
        if ajoutee is None:
            raise ExpressionRefusee(f"« {expression} » est déjà dans le dictionnaire")

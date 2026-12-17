"""Ouvre les dépôts sur la base de DATABASE_URL."""

from functools import lru_cache

from sqlalchemy import Engine

from jobbip.config import ConfigurationInvalide, configuration
from jobbip.domaine.ports import (
    DepotComptes,
    DepotContacts,
    DepotCVs,
    DepotEnvois,
    DepotExpressions,
    DepotExpressionsLues,
    DepotIndisponible,
    DepotOffres,
    DepotPassages,
    DepotProfils,
    DepotRelances,
    DepotSignalements,
    Vitrine,
)
from jobbip.persistance.comptes import DepotComptesSQL
from jobbip.persistance.contacts import DepotContactsSQL, DepotEnvoisSQL
from jobbip.persistance.cvs import DepotCVsSQL
from jobbip.persistance.db import creer_moteur
from jobbip.persistance.depots import DepotExpressionsSQL, DepotOffresSQL
from jobbip.persistance.passages import DepotPassagesSQL
from jobbip.persistance.profils import DepotProfilsSQL
from jobbip.persistance.relances import DepotRelancesSQL
from jobbip.persistance.signalements import DepotSignalementsSQL
from jobbip.persistance.vitrine import VitrineSQL


@lru_cache(maxsize=1)
def _moteur() -> Engine:
    try:
        return creer_moteur(configuration().database_url)
    except ConfigurationInvalide as e:
        raise DepotIndisponible(str(e)) from None


def ouvrir_offres() -> DepotOffres:
    return DepotOffresSQL(_moteur())


def ouvrir_expressions() -> DepotExpressions:
    return DepotExpressionsSQL(_moteur())


def ouvrir_expressions_lues() -> DepotExpressionsLues:
    return DepotExpressionsSQL(_moteur())


def ouvrir_comptes() -> DepotComptes:
    return DepotComptesSQL(_moteur())


def ouvrir_contacts() -> DepotContacts:
    return DepotContactsSQL(_moteur())


def ouvrir_envois() -> DepotEnvois:
    return DepotEnvoisSQL(_moteur(), configuration().signalements_max)


def ouvrir_signalements() -> DepotSignalements:
    return DepotSignalementsSQL(_moteur())


def ouvrir_profils() -> DepotProfils:
    return DepotProfilsSQL(_moteur())


def ouvrir_vitrine() -> Vitrine:
    return VitrineSQL(_moteur())


def ouvrir_passages() -> DepotPassages:
    return DepotPassagesSQL(_moteur())


def ouvrir_relances() -> DepotRelances:
    return DepotRelancesSQL(_moteur())


def ouvrir_cvs() -> DepotCVs:
    return DepotCVsSQL(_moteur())

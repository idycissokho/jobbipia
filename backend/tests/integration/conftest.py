"""Vraie base PostgreSQL de test, créée par les migrations et vidée après chaque test."""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from pydantic import SecretStr
from sqlalchemy import Engine, text
from sqlalchemy.exc import OperationalError

from jobbip.persistance.db import creer_moteur
from jobbip.persistance.tables import Base

URL = os.environ.get("JOBBIP_TEST_DATABASE_URL", "postgresql://jobbip:test@127.0.0.1:5433/jobbip_test")


def alembic(moteur: Engine) -> Config:
    config = Config(Path(__file__).parents[2] / "alembic.ini")
    config.attributes["moteur"] = moteur
    return config


@pytest.fixture(scope="session")
def moteur() -> Iterator[Engine]:
    moteur = creer_moteur(SecretStr(URL))
    # ces tests effacent tout : jamais sur une autre base
    assert (moteur.url.database or "").endswith("_test"), "la base de test doit finir par _test"
    try:
        moteur.connect().close()
    except OperationalError:
        if os.environ.get("CI"):
            raise
        pytest.skip("base de test absente : docker compose -f compose.test.yaml up -d --wait")
    command.downgrade(alembic(moteur), "base")
    command.upgrade(alembic(moteur), "head")
    yield moteur
    moteur.dispose()


@pytest.fixture
def base(moteur: Engine) -> Iterator[Engine]:
    yield moteur
    tables = ", ".join(t.name for t in Base.metadata.sorted_tables)
    with moteur.begin() as connexion:
        connexion.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))

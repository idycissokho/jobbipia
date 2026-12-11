"""Connexion à PostgreSQL."""

from pydantic import SecretStr
from sqlalchemy import Engine, create_engine, make_url


def creer_moteur(url: SecretStr) -> Engine:
    """Le moteur ne montre ni le mot de passe, ni les valeurs envoyées dans ses erreurs."""
    return create_engine(
        make_url(url.get_secret_value()).set(drivername="postgresql+psycopg"),
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": 5},
    )

"""Alembic : applique les migrations sur la base de DATABASE_URL, ou sur le moteur donné par les tests."""

from alembic import context

from jobbip.config import configuration
from jobbip.persistance.db import creer_moteur
from jobbip.persistance.tables import Base

if context.is_offline_mode():
    raise SystemExit("Les migrations demandent une base démarrée : docker compose up -d")

moteur = context.config.attributes.get("moteur") or creer_moteur(configuration().database_url)
with moteur.connect() as connexion:
    context.configure(connection=connexion, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()

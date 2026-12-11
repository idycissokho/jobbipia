"""Connexion par lien magique, adresse à confirmer, ville facultative."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "utilisateurs",
        sa.Column(
            "confirme_le", sa.DateTime(timezone=True), nullable=True, comment="Premier lien utilisé ; vide = aucun bip"
        ),
    )
    op.alter_column("profils", "ville", existing_type=sa.Text(), nullable=True)
    op.create_check_constraint(op.f("ck_profils_lieu"), "profils", "partout OR ville IS NOT NULL")
    op.create_table(
        "liens_connexion",
        sa.Column("empreinte", sa.Text(), nullable=False, comment="SHA-256 du jeton, jamais le jeton"),
        sa.Column("utilisateur_id", sa.BigInteger(), nullable=False),
        sa.Column("cree_le", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expire_le", sa.DateTime(timezone=True), nullable=False),
        sa.Column("utilise_le", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "inscription",
            postgresql.JSONB(),
            nullable=True,
            comment="Ce que ce lien confirme ; vidé dès qu'un lien est utilisé",
        ),
        sa.ForeignKeyConstraint(
            ["utilisateur_id"], ["utilisateurs.id"], name=op.f("fk_liens_connexion_utilisateur_id"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("empreinte", name=op.f("pk_liens_connexion")),
    )
    op.create_index(op.f("ix_liens_connexion_utilisateur_id"), "liens_connexion", ["utilisateur_id"])
    op.create_table(
        "sessions",
        sa.Column("empreinte", sa.Text(), nullable=False, comment="SHA-256 du cookie, jamais le cookie"),
        sa.Column("utilisateur_id", sa.BigInteger(), nullable=False),
        sa.Column("cree_le", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expire_le", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["utilisateur_id"], ["utilisateurs.id"], name=op.f("fk_sessions_utilisateur_id"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("empreinte", name=op.f("pk_sessions")),
    )
    op.create_index(op.f("ix_sessions_utilisateur_id"), "sessions", ["utilisateur_id"])


def downgrade() -> None:
    op.drop_table("sessions")
    op.drop_table("liens_connexion")
    op.drop_constraint(op.f("ck_profils_lieu"), "profils", type_="check")
    op.execute("UPDATE profils SET ville = '' WHERE ville IS NULL")
    op.alter_column("profils", "ville", existing_type=sa.Text(), nullable=False)
    op.drop_column("utilisateurs", "confirme_le")

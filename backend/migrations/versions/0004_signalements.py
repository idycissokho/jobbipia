"""Offres signalées comme louches."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "signalements",
        sa.Column("offre_id", sa.BigInteger(), nullable=False),
        sa.Column("utilisateur_id", sa.BigInteger(), nullable=False),
        sa.Column("cree_le", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["offre_id"], ["offres.id"], name=op.f("fk_signalements_offre_id"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["utilisateur_id"], ["utilisateurs.id"], name=op.f("fk_signalements_utilisateur_id"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("offre_id", "utilisateur_id", name=op.f("pk_signalements")),
    )
    op.create_index(op.f("ix_signalements_utilisateur_id"), "signalements", ["utilisateur_id"])


def downgrade() -> None:
    op.drop_table("signalements")

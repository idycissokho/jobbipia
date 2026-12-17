"""Le fichier du CV, chiffré, effacé avec le compte (F29, ADR 0007)."""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "cvs",
        sa.Column("utilisateur_id", sa.BigInteger(), nullable=False),
        sa.Column("chiffre", sa.LargeBinary(), nullable=False),
        sa.Column("garde_le", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["utilisateur_id"], ["utilisateurs.id"], name=op.f("fk_cvs_utilisateur_id"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("utilisateur_id", name=op.f("pk_cvs")),
    )


def downgrade() -> None:
    op.drop_table("cvs")

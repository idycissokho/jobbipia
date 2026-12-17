"""Le bip part à l'heure choisie par la personne (F27, ADR 0007)."""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "profils",
        sa.Column(
            "heure_bip",
            sa.SmallInteger(),
            server_default=sa.text("7"),
            nullable=False,
            comment="Heure de Dakar à laquelle part le bip du jour",
        ),
    )
    op.create_check_constraint(op.f("ck_profils_heure_bip"), "profils", "heure_bip IN (7, 10, 13, 18)")


def downgrade() -> None:
    op.drop_constraint(op.f("ck_profils_heure_bip"), "profils", type_="check")
    op.drop_column("profils", "heure_bip")

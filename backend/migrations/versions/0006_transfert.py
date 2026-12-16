"""Numéro déjà relié à un autre compte : la personne doit répondre OUI (F23)."""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "utilisateurs",
        sa.Column(
            "transfert_demande_le",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="Code reçu alors que le numéro est à un autre compte ; OUI attendu",
        ),
    )


def downgrade() -> None:
    op.drop_column("utilisateurs", "transfert_demande_le")

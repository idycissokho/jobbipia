"""Bips : numéro WhatsApp à confirmer, arrêt des messages."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

QUAND = sa.DateTime(timezone=True)


def upgrade() -> None:
    table = "utilisateurs"
    op.add_column(
        table, sa.Column("telephone_confirme_le", QUAND, nullable=True, comment="Vide = aucun message à ce numéro")
    )
    op.add_column(table, sa.Column("code_telephone", sa.Text(), nullable=True, comment="À recevoir de ce numéro"))
    op.add_column(table, sa.Column("bips_arretes_le", QUAND, nullable=True, comment="STOP ou lien d'un mail"))
    op.add_column(table, sa.Column("cle_arret", sa.Uuid(), nullable=False, server_default=sa.text("gen_random_uuid()")))
    op.create_index("uq_utilisateurs_cle_arret", table, ["cle_arret"], unique=True)
    # un numéro non confirmé n'est à personne : il ne doit pas bloquer son vrai propriétaire
    op.drop_constraint(op.f("uq_utilisateurs_telephone"), table, type_="unique")
    op.create_index(
        "uq_utilisateurs_telephone",
        table,
        ["telephone"],
        unique=True,
        postgresql_where=sa.text("telephone_confirme_le IS NOT NULL"),
    )


def downgrade() -> None:
    table = "utilisateurs"
    op.drop_index("uq_utilisateurs_telephone", table)
    op.execute("UPDATE utilisateurs SET telephone = NULL WHERE telephone_confirme_le IS NULL AND email IS NOT NULL")
    op.create_unique_constraint(op.f("uq_utilisateurs_telephone"), table, ["telephone"])
    op.drop_index("uq_utilisateurs_cle_arret", table)
    for colonne in ("cle_arret", "bips_arretes_le", "code_telephone", "telephone_confirme_le"):
        op.drop_column(table, colonne)

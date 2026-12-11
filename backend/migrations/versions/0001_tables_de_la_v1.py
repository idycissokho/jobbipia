"""Tables de la première version."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "expressions",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("expression", sa.Text(), nullable=False),
        sa.Column("metier", sa.Text(), nullable=False),
        sa.Column("origine", sa.Text(), nullable=False),
        sa.Column("validee", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.CheckConstraint("origine IN ('code', 'groq', 'manuel')", name=op.f("ck_expressions_origine")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_expressions")),
        sa.UniqueConstraint("expression", name=op.f("uq_expressions_expression")),
    )
    op.create_table(
        "groq_quota",
        sa.Column("jour", sa.Date(), nullable=False),
        sa.Column("requetes", sa.SmallInteger(), server_default=sa.text("0"), nullable=False),
        sa.Column("limite", sa.BigInteger(), nullable=True, comment="x-ratelimit-limit-requests"),
        sa.Column("restantes", sa.BigInteger(), nullable=True, comment="x-ratelimit-remaining-requests"),
        sa.PrimaryKeyConstraint("jour", name=op.f("pk_groq_quota")),
    )
    op.create_table(
        "offres",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("lien", sa.Text(), nullable=False),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("titre", sa.Text(), nullable=False),
        sa.Column("entreprise", sa.Text(), nullable=False),
        sa.Column("ville", sa.Text(), nullable=False),
        sa.Column("contrat", sa.Text(), nullable=False),
        sa.Column("metiers", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("annees", sa.SmallInteger(), nullable=True),
        sa.Column("diplome", sa.SmallInteger(), nullable=True),
        sa.Column("date_limite", sa.Date(), nullable=True, comment="Écrite dans l'annonce ; vide = non précisée"),
        sa.Column("retrait_prevu_le", sa.Date(), nullable=True, comment="Date du site, à ne jamais montrer"),
        sa.Column("texte", sa.Text(), nullable=False),
        sa.Column("cle_doublon", sa.Text(), nullable=False),
        sa.Column("active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("vue_le", sa.Date(), nullable=False),
        sa.Column("modifiee_le", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_offres")),
        sa.UniqueConstraint("lien", name=op.f("uq_offres_lien")),
    )
    op.create_index(op.f("ix_offres_cle_doublon"), "offres", ["cle_doublon"], unique=False)
    op.create_index(op.f("ix_offres_date_limite"), "offres", ["date_limite"], unique=False)
    op.create_index("ix_offres_metiers", "offres", ["metiers"], unique=False, postgresql_using="gin")
    op.create_table(
        "utilisateurs",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("prenom", sa.Text(), nullable=True),
        sa.Column("email", sa.Text(), nullable=True),
        sa.Column("telephone", sa.Text(), nullable=True),
        sa.Column("consentement_le", sa.DateTime(timezone=True), nullable=False),
        sa.Column("cree_le", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("supprime_le", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "supprime_le IS NOT NULL OR email IS NOT NULL OR telephone IS NOT NULL",
            name=op.f("ck_utilisateurs_joignable"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_utilisateurs")),
        sa.UniqueConstraint("telephone", name=op.f("uq_utilisateurs_telephone")),
    )
    op.create_index("uq_utilisateurs_email", "utilisateurs", [sa.literal_column("lower(email)")], unique=True)
    op.create_table(
        "envois",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("utilisateur_id", sa.BigInteger(), nullable=False),
        sa.Column("offre_id", sa.BigInteger(), nullable=False),
        sa.Column("jour", sa.Date(), nullable=False),
        sa.Column("canal", sa.Text(), nullable=False),
        sa.Column("score", sa.SmallInteger(), nullable=False),
        sa.Column("envoye_le", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("canal IN ('email', 'whatsapp')", name=op.f("ck_envois_canal")),
        sa.ForeignKeyConstraint(["offre_id"], ["offres.id"], name=op.f("fk_envois_offre_id")),
        sa.ForeignKeyConstraint(
            ["utilisateur_id"], ["utilisateurs.id"], name=op.f("fk_envois_utilisateur_id"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_envois")),
        sa.UniqueConstraint("utilisateur_id", "jour", name=op.f("uq_envois_utilisateur_id_jour")),
    )
    op.create_index(op.f("ix_envois_offre_id"), "envois", ["offre_id"], unique=False)
    op.create_table(
        "groq_lus",
        sa.Column("offre_id", sa.BigInteger(), nullable=False),
        sa.Column("lu_le", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["offre_id"], ["offres.id"], name=op.f("fk_groq_lus_offre_id"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("offre_id", name=op.f("pk_groq_lus")),
    )
    op.create_table(
        "profils",
        sa.Column("utilisateur_id", sa.BigInteger(), nullable=False),
        sa.Column("metiers", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("ville", sa.Text(), nullable=False),
        sa.Column("partout", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("contrats", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("annees", sa.SmallInteger(), server_default=sa.text("0"), nullable=False),
        sa.Column("diplome", sa.SmallInteger(), nullable=True),
        sa.Column("seuil", sa.SmallInteger(), server_default=sa.text("70"), nullable=False),
        sa.Column("canal", sa.Text(), nullable=False),
        sa.CheckConstraint("canal IN ('email', 'whatsapp')", name=op.f("ck_profils_canal")),
        sa.CheckConstraint("seuil BETWEEN 0 AND 100", name=op.f("ck_profils_seuil")),
        sa.ForeignKeyConstraint(
            ["utilisateur_id"], ["utilisateurs.id"], name=op.f("fk_profils_utilisateur_id"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("utilisateur_id", name=op.f("pk_profils")),
    )


def downgrade() -> None:
    op.drop_table("profils")
    op.drop_table("groq_lus")
    op.drop_index(op.f("ix_envois_offre_id"), table_name="envois")
    op.drop_table("envois")
    op.drop_index("uq_utilisateurs_email", table_name="utilisateurs")
    op.drop_table("utilisateurs")
    op.drop_index("ix_offres_metiers", table_name="offres", postgresql_using="gin")
    op.drop_index(op.f("ix_offres_date_limite"), table_name="offres")
    op.drop_index(op.f("ix_offres_cle_doublon"), table_name="offres")
    op.drop_table("offres")
    op.drop_table("groq_quota")
    op.drop_table("expressions")

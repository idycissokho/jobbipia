"""Tables de JobBip IA (docs/01-architecture.md, §6). Tout changement passe par une migration Alembic."""

from datetime import date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    LargeBinary,
    MetaData,
    SmallInteger,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "pk": "pk_%(table_name)s",
        }
    )
    type_annotation_map = {  # noqa: RUF012 - attribut attendu par SQLAlchemy
        str: Text,
        int: SmallInteger,
        datetime: DateTime(timezone=True),
        list[str]: ARRAY(Text),
    }


class OffreTable(Base):
    __tablename__ = "offres"
    __table_args__ = (Index("ix_offres_metiers", "metiers", postgresql_using="gin"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    lien: Mapped[str] = mapped_column(unique=True)
    source: Mapped[str]
    titre: Mapped[str]
    entreprise: Mapped[str]
    ville: Mapped[str]
    contrat: Mapped[str]
    metiers: Mapped[list[str]]
    annees: Mapped[int | None]
    diplome: Mapped[int | None]
    date_limite: Mapped[date | None] = mapped_column(index=True, comment="Écrite dans l'annonce ; vide = non précisée")
    retrait_prevu_le: Mapped[date | None] = mapped_column(comment="Date du site, à ne jamais montrer")
    texte: Mapped[str]
    cle_doublon: Mapped[str] = mapped_column(index=True)
    active: Mapped[bool] = mapped_column(server_default=text("true"))
    vue_le: Mapped[date]
    modifiee_le: Mapped[datetime] = mapped_column(server_default=func.now())


class UtilisateurTable(Base):
    __tablename__ = "utilisateurs"
    __table_args__ = (
        # un compte supprimé est vidé de ses données personnelles
        CheckConstraint("supprime_le IS NOT NULL OR email IS NOT NULL OR telephone IS NOT NULL", name="joignable"),
        Index("uq_utilisateurs_email", text("lower(email)"), unique=True),
        Index("uq_utilisateurs_cle_arret", "cle_arret", unique=True),
        # un numéro non confirmé n'est à personne
        Index(
            "uq_utilisateurs_telephone",
            "telephone",
            unique=True,
            postgresql_where=text("telephone_confirme_le IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    prenom: Mapped[str | None]
    email: Mapped[str | None]
    telephone: Mapped[str | None]
    consentement_le: Mapped[datetime]
    cree_le: Mapped[datetime] = mapped_column(server_default=func.now())
    confirme_le: Mapped[datetime | None] = mapped_column(comment="Premier lien utilisé ; vide = aucun bip")
    telephone_confirme_le: Mapped[datetime | None] = mapped_column(comment="Vide = aucun message à ce numéro")
    code_telephone: Mapped[str | None] = mapped_column(comment="À recevoir de ce numéro")
    bips_arretes_le: Mapped[datetime | None] = mapped_column(comment="STOP ou lien d'un mail")
    transfert_demande_le: Mapped[datetime | None] = mapped_column(
        comment="Code reçu alors que le numéro est à un autre compte ; OUI attendu"
    )
    cle_arret: Mapped[UUID] = mapped_column(server_default=text("gen_random_uuid()"))
    supprime_le: Mapped[datetime | None]


class ProfilTable(Base):
    __tablename__ = "profils"
    __table_args__ = (
        CheckConstraint("canal IN ('email', 'whatsapp')", name="canal"),
        CheckConstraint("seuil BETWEEN 0 AND 100", name="seuil"),
        CheckConstraint("partout OR ville IS NOT NULL", name="lieu"),
        CheckConstraint("heure_bip IN (7, 10, 13, 18)", name="heure_bip"),
    )

    utilisateur_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("utilisateurs.id", ondelete="CASCADE"), primary_key=True
    )
    metiers: Mapped[list[str]]
    ville: Mapped[str | None]
    partout: Mapped[bool] = mapped_column(server_default=text("false"))
    contrats: Mapped[list[str]]
    annees: Mapped[int] = mapped_column(server_default=text("0"))
    diplome: Mapped[int | None]
    seuil: Mapped[int] = mapped_column(server_default=text("70"))
    heure_bip: Mapped[int] = mapped_column(
        SmallInteger, server_default=text("7"), comment="Heure de Dakar à laquelle part le bip du jour"
    )
    canal: Mapped[str]


class LienConnexionTable(Base):
    __tablename__ = "liens_connexion"

    empreinte: Mapped[str] = mapped_column(primary_key=True, comment="SHA-256 du jeton, jamais le jeton")
    utilisateur_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("utilisateurs.id", ondelete="CASCADE"), index=True
    )
    cree_le: Mapped[datetime]
    expire_le: Mapped[datetime]
    utilise_le: Mapped[datetime | None]
    inscription: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB(none_as_null=True), comment="Ce que ce lien confirme ; vidé dès qu'un lien est utilisé"
    )


class SessionTable(Base):
    __tablename__ = "sessions"

    empreinte: Mapped[str] = mapped_column(primary_key=True, comment="SHA-256 du cookie, jamais le cookie")
    utilisateur_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("utilisateurs.id", ondelete="CASCADE"), index=True
    )
    cree_le: Mapped[datetime]
    expire_le: Mapped[datetime]


class RelanceTable(Base):
    __tablename__ = "relances"
    __table_args__ = (UniqueConstraint("utilisateur_id", "jour"),)  # une relance par jour, garantie par la base

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    utilisateur_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("utilisateurs.id", ondelete="CASCADE"))
    jour: Mapped[date]
    faite_le: Mapped[datetime]


class CvTable(Base):
    """Le fichier du CV, chiffré par l'application (F29) : la base ne voit jamais le PDF en clair."""

    __tablename__ = "cvs"

    utilisateur_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("utilisateurs.id", ondelete="CASCADE"), primary_key=True
    )
    chiffre: Mapped[bytes] = mapped_column(LargeBinary)
    garde_le: Mapped[datetime]


class EnvoiTable(Base):
    __tablename__ = "envois"
    __table_args__ = (
        UniqueConstraint("utilisateur_id", "jour"),  # un message par jour au maximum, garanti par la base
        CheckConstraint("canal IN ('email', 'whatsapp')", name="canal"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    utilisateur_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("utilisateurs.id", ondelete="CASCADE"))
    offre_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("offres.id"), index=True)
    jour: Mapped[date]
    canal: Mapped[str]
    score: Mapped[int]
    envoye_le: Mapped[datetime | None]


class SignalementTable(Base):
    __tablename__ = "signalements"

    offre_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("offres.id", ondelete="CASCADE"), primary_key=True)
    utilisateur_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("utilisateurs.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    cree_le: Mapped[datetime] = mapped_column(server_default=func.now())


class GroqLuTable(Base):
    __tablename__ = "groq_lus"

    offre_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("offres.id", ondelete="CASCADE"), primary_key=True)
    lu_le: Mapped[datetime] = mapped_column(server_default=func.now())


class GroqQuotaTable(Base):
    __tablename__ = "groq_quota"

    jour: Mapped[date] = mapped_column(primary_key=True)
    requetes: Mapped[int] = mapped_column(server_default=text("0"))
    limite: Mapped[int | None] = mapped_column(BigInteger, comment="x-ratelimit-limit-requests")
    restantes: Mapped[int | None] = mapped_column(BigInteger, comment="x-ratelimit-remaining-requests")


class ExpressionTable(Base):
    __tablename__ = "expressions"
    __table_args__ = (CheckConstraint("origine IN ('code', 'groq', 'manuel')", name="origine"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    expression: Mapped[str] = mapped_column(unique=True)
    metier: Mapped[str]
    origine: Mapped[str]
    validee: Mapped[bool] = mapped_column(server_default=text("false"))


class PassageTable(Base):
    """Un lancement de `python -m jobbip.pipeline` : des chiffres sur les annonces, rien sur les personnes."""

    __tablename__ = "passages"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    debut: Mapped[datetime] = mapped_column(index=True)
    fin: Mapped[datetime]
    avec_collecte: Mapped[bool]
    sites: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    raisons: Mapped[list[list[Any]]] = mapped_column(JSONB, comment="[raison publique, nombre]")

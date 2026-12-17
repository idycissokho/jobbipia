"""Les tables sont créées, annulables et garantissent les règles importantes."""

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Engine, inspect, text
from sqlalchemy.exc import IntegrityError

from jobbip.persistance.tables import Base
from tests.integration.conftest import alembic

TABLES = {
    "offres",
    "utilisateurs",
    "profils",
    "envois",
    "groq_lus",
    "groq_quota",
    "expressions",
    "liens_connexion",
    "sessions",
}

OFFRE = """INSERT INTO offres (lien, source, titre, entreprise, ville, contrat, metiers, texte, cle_doublon, vue_le)
           VALUES (:lien, 'Liggeybi', 'Chauffeur', 'Exemple', 'Dakar', 'cdd', '{transport}', '', '', '2026-12-10')"""
UTILISATEUR = "INSERT INTO utilisateurs (prenom, email, consentement_le) VALUES ('Awa', :email, now())"
ENVOI = """INSERT INTO envois (utilisateur_id, offre_id, jour, canal, score)
           VALUES (1, :offre, :jour, 'email', 80)"""


def test_les_tables_s_annulent_et_se_recreent(base: Engine) -> None:
    assert set(inspect(base).get_table_names()) >= TABLES
    command.downgrade(alembic(base), "base")
    assert not TABLES & set(inspect(base).get_table_names())
    command.upgrade(alembic(base), "head")
    assert set(inspect(base).get_table_names()) >= TABLES


def test_les_migrations_et_le_code_decrivent_les_memes_tables(base: Engine) -> None:
    with base.connect() as connexion:
        assert compare_metadata(MigrationContext.configure(connexion), Base.metadata) == []


def test_index_de_recherche(base: Engine) -> None:
    index = {i["name"]: i for i in inspect(base).get_indexes("offres")}
    assert {"ix_offres_cle_doublon", "ix_offres_date_limite", "ix_offres_metiers"} <= set(index)
    assert index["ix_offres_metiers"]["dialect_options"]["postgresql_using"] == "gin"


def test_un_lien_n_existe_qu_une_fois(base: Engine) -> None:
    with base.begin() as c:
        c.execute(text(OFFRE), {"lien": "a"})
    with pytest.raises(IntegrityError, match="uq_offres_lien"), base.begin() as c:
        c.execute(text(OFFRE), {"lien": "a"})


def test_un_seul_message_par_jour_et_par_utilisateur(base: Engine) -> None:
    with base.begin() as c:
        c.execute(text(UTILISATEUR), {"email": "a@exemple.sn"})
        c.execute(text(OFFRE), [{"lien": "a"}, {"lien": "b"}])
        c.execute(text(ENVOI), [{"offre": 1, "jour": "2026-12-10"}, {"offre": 2, "jour": "2026-12-11"}])
    with pytest.raises(IntegrityError, match="uq_envois_utilisateur_id_jour"), base.begin() as c:
        c.execute(text(ENVOI), {"offre": 2, "jour": "2026-12-10"})


def test_une_annonce_n_est_lue_qu_une_fois_par_groq(base: Engine) -> None:
    with base.begin() as c:
        c.execute(text(OFFRE), {"lien": "a"})
        c.execute(text("INSERT INTO groq_lus (offre_id) VALUES (1)"))
    with pytest.raises(IntegrityError, match="pk_groq_lus"), base.begin() as c:
        c.execute(text("INSERT INTO groq_lus (offre_id) VALUES (1)"))


def test_une_expression_est_unique(base: Engine) -> None:
    requete = text("INSERT INTO expressions (expression, metier, origine) VALUES ('chauffeur', 'transport', 'code')")
    with base.begin() as c:
        c.execute(requete)
    with pytest.raises(IntegrityError, match="uq_expressions_expression"), base.begin() as c:
        c.execute(requete)


def test_un_utilisateur_est_joignable_et_son_mail_unique(base: Engine) -> None:
    with pytest.raises(IntegrityError, match="ck_utilisateurs_joignable"), base.begin() as c:
        c.execute(text(UTILISATEUR), {"email": None})
    with base.begin() as c:
        c.execute(text(UTILISATEUR), {"email": "a@exemple.sn"})
    with pytest.raises(IntegrityError, match="uq_utilisateurs_email"), base.begin() as c:
        c.execute(text(UTILISATEUR), {"email": "A@Exemple.sn"})


def test_le_bip_ne_part_qu_a_une_heure_proposee(base: Engine) -> None:
    with base.begin() as c:
        c.execute(text(UTILISATEUR), {"email": "a@exemple.sn"})
        identifiant = c.scalar(text("SELECT id FROM utilisateurs"))
        c.execute(
            text(
                "INSERT INTO profils (utilisateur_id, metiers, contrats, canal, partout)"
                " VALUES (:u, '{rh}', '{cdi}', 'email', true)"
            ),
            {"u": identifiant},
        )
        assert c.scalar(text("SELECT heure_bip FROM profils")) == 7
    with pytest.raises(IntegrityError, match="ck_profils_heure_bip"), base.begin() as c:
        c.execute(text("UPDATE profils SET heure_bip = 9"))


def test_supprimer_un_utilisateur_efface_ses_donnees(base: Engine) -> None:
    with base.begin() as c:
        c.execute(text(UTILISATEUR), {"email": "a@exemple.sn"})
        c.execute(text(OFFRE), {"lien": "a"})
        c.execute(text(ENVOI), {"offre": 1, "jour": "2026-12-10"})
        c.execute(
            text(
                "INSERT INTO profils (utilisateur_id, metiers, ville, contrats, canal) "
                "VALUES (1, '{}', '', '{}', 'email')"
            )
        )
        c.execute(text("DELETE FROM utilisateurs"))
        restes = [c.scalar(text(f"SELECT count(*) FROM {t}")) for t in ("profils", "envois", "offres")]
    assert restes == [0, 0, 1]

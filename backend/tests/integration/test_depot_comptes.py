"""Comptes, liens et sessions dans une vraie base."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta

import pytest
from sqlalchemy import Engine, text

from jobbip.domaine.comptes import LIENS_PAR_HEURE, Inscription, NouveauLien, NouvelleSession
from jobbip.persistance.comptes import DepotComptesSQL
from tests.faux_comptes import DEBUT

AWA = Inscription(
    prenom="Awa",
    email="awa@exemple.sn",
    metiers=("comptabilite",),
    ville="Dakar",
    annees=10,
    diplome=3,
    consentement_le=DEBUT,
)


@pytest.fixture
def depot(base: Engine) -> DepotComptesSQL:
    return DepotComptesSQL(base)


def lien(empreinte: str, **apres: int) -> NouveauLien:
    cree_le = DEBUT + timedelta(**apres)
    return NouveauLien(empreinte, cree_le, cree_le + timedelta(minutes=15))


def session(empreinte: str, **apres: int) -> NouvelleSession:
    cree_le = DEBUT + timedelta(**apres)
    return NouvelleSession(empreinte, cree_le, cree_le + timedelta(days=30))


def lire(base: Engine, requete: str) -> list[tuple[object, ...]]:
    with base.connect() as c:
        return [tuple(x) for x in c.execute(text(requete))]


def test_une_inscription_cree_un_compte_a_confirmer(base: Engine, depot: DepotComptesSQL) -> None:
    assert depot.inscrire(AWA, lien("l1")) == "Awa"
    assert lire(base, "SELECT prenom, email, telephone, consentement_le, confirme_le FROM utilisateurs") == [
        ("Awa", "awa@exemple.sn", None, DEBUT, None)
    ]
    assert lire(base, "SELECT metiers, ville, partout, annees, diplome, seuil, canal FROM profils") == [
        (["comptabilite"], "Dakar", False, 10, 3, 70, "email")
    ]
    assert lire(base, "SELECT contrats FROM profils") == [(["cdi", "cdd", "freelance", "interim"],)]


def test_sans_ville(base: Engine, depot: DepotComptesSQL) -> None:
    depot.inscrire(replace(AWA, ville=None), lien("l1"))
    assert lire(base, "SELECT ville, partout FROM profils") == [(None, True)]


NOM_ET_VILLE = "SELECT prenom, ville, annees FROM utilisateurs JOIN profils ON utilisateur_id = id"


@pytest.mark.parametrize(("clic", "attendu"), [("l1", ("Awa", "Dakar", 10)), ("l2", ("Intrus", None, 0))])
def test_chaque_lien_confirme_sa_propre_inscription(
    base: Engine, depot: DepotComptesSQL, clic: str, attendu: tuple[object, ...]
) -> None:
    """Réinscrire l'adresse d'un autre ne change pas ce que son premier lien confirme."""
    depot.inscrire(AWA, lien("l1"))
    plus_tard = DEBUT + timedelta(minutes=1)
    intrus = replace(AWA, prenom="Intrus", ville=None, annees=0, consentement_le=plus_tard)
    assert depot.inscrire(intrus, lien("l2")) == "Intrus"
    assert depot.ouvrir_session(clic, session("s1", minutes=2))
    assert lire(base, NOM_ET_VILLE) == [attendu]
    assert lire(base, "SELECT consentement_le FROM utilisateurs") == [(DEBUT if clic == "l1" else plus_tard,)]


def test_apres_l_utilisation_le_lien_ne_garde_plus_de_donnees(base: Engine, depot: DepotComptesSQL) -> None:
    depot.inscrire(AWA, lien("l1"))
    depot.inscrire(AWA, lien("l2"))
    depot.ouvrir_session("l1", session("s1"))
    assert lire(base, "SELECT inscription FROM liens_connexion") == [(None,), (None,)]


def test_au_dela_de_la_limite_rien_n_est_change(base: Engine, depot: DepotComptesSQL) -> None:
    depot.inscrire(AWA, lien("l1"))
    for i in range(2, LIENS_PAR_HEURE + 1):
        depot.ajouter_lien("awa@exemple.sn", lien(f"l{i}"))
    assert depot.inscrire(replace(AWA, prenom="Intrus", ville="Thiès"), lien("trop")) is None
    assert depot.ouvrir_session("l2", session("s1"))
    assert lire(base, NOM_ET_VILLE) == [("Awa", "Dakar", 10)]


def test_le_menage_attend_la_fin_d_un_lien_encore_valable(base: Engine, depot: DepotComptesSQL) -> None:
    depot.inscrire(AWA, lien("l1"))
    depot.ajouter_lien("awa@exemple.sn", lien("l2", days=7))
    depot.purger(DEBUT + timedelta(days=7, minutes=5))
    assert depot.ouvrir_session("l2", session("s1", days=7, minutes=6))


def test_une_inscription_ne_remplace_jamais_un_compte_confirme(base: Engine, depot: DepotComptesSQL) -> None:
    depot.inscrire(AWA, lien("l1"))
    assert depot.ouvrir_session("l1", session("s1"))
    avant = lire(base, "SELECT * FROM utilisateurs JOIN profils ON utilisateur_id = id")
    intrus = replace(AWA, prenom="Intrus", ville="Thiès", consentement_le=DEBUT + timedelta(days=1))
    assert depot.inscrire(intrus, lien("l2", minutes=1)) == "Awa"  # un simple lien de connexion est envoyé
    assert lire(base, "SELECT * FROM utilisateurs JOIN profils ON utilisateur_id = id") == avant


def test_le_lien_confirme_l_adresse_et_ne_sert_qu_une_fois(base: Engine, depot: DepotComptesSQL) -> None:
    depot.inscrire(AWA, lien("l1"))
    depot.ajouter_lien("awa@exemple.sn", lien("l2"))
    assert depot.ouvrir_session("l1", session("s1", minutes=5))
    assert not depot.ouvrir_session("l1", session("s2", minutes=5))
    assert not depot.ouvrir_session("l2", session("s3", minutes=5))  # les autres liens ne servent plus
    assert lire(base, "SELECT confirme_le FROM utilisateurs") == [(DEBUT + timedelta(minutes=5),)]
    identifiant = depot.utilisateur("s1", DEBUT + timedelta(days=1))
    assert [(identifiant,)] == lire(base, "SELECT id FROM utilisateurs")


def test_deux_clics_en_meme_temps_n_ouvrent_qu_une_session(depot: DepotComptesSQL) -> None:
    depot.inscrire(AWA, lien("l1"))
    with ThreadPoolExecutor(8) as fils:
        resultats = list(fils.map(lambda i: depot.ouvrir_session("l1", session(f"s{i}")), range(8)))
    assert resultats.count(True) == 1


def test_lien_et_session_expirent(depot: DepotComptesSQL) -> None:
    depot.inscrire(AWA, lien("l1"))
    assert not depot.ouvrir_session("l1", session("s1", minutes=15))
    assert depot.ouvrir_session("l1", session("s1", minutes=14))
    assert depot.utilisateur("s1", DEBUT + timedelta(days=29)) is not None
    assert depot.utilisateur("s1", DEBUT + timedelta(days=30, minutes=14)) is None


def test_fermer_une_session(depot: DepotComptesSQL) -> None:
    depot.inscrire(AWA, lien("l1"))
    depot.ouvrir_session("l1", session("s1"))
    depot.fermer_session("inconnue")
    assert depot.utilisateur("s1", DEBUT) is not None
    depot.fermer_session("s1")
    assert depot.utilisateur("s1", DEBUT) is None


def test_adresse_inconnue(base: Engine, depot: DepotComptesSQL) -> None:
    assert depot.ajouter_lien("awa@exemple.sn", lien("l1")) is None
    assert lire(base, "SELECT * FROM liens_connexion") == []


def test_peu_de_mails_par_heure_a_la_meme_adresse(depot: DepotComptesSQL) -> None:
    depot.inscrire(AWA, lien("debut"))
    with ThreadPoolExecutor(8) as fils:
        envois = list(fils.map(lambda i: depot.ajouter_lien("awa@exemple.sn", lien(f"l{i}")), range(8)))
    assert envois.count("Awa") == LIENS_PAR_HEURE - 1
    assert depot.inscrire(AWA, lien("trop", minutes=59)) is None
    assert depot.ajouter_lien("awa@exemple.sn", lien("encore", minutes=60)) == "Awa"


def test_se_connecter_ne_remet_pas_la_limite_a_zero(depot: DepotComptesSQL) -> None:
    depot.inscrire(AWA, lien("l1"))
    for i in range(2, LIENS_PAR_HEURE + 1):
        depot.ajouter_lien("awa@exemple.sn", lien(f"l{i}"))
    assert depot.ouvrir_session("l1", session("s1"))
    assert depot.ajouter_lien("awa@exemple.sn", lien("trop", minutes=1)) is None


def test_le_menage_efface_seulement_ce_qui_est_perime(base: Engine, depot: DepotComptesSQL) -> None:
    depot.inscrire(AWA, lien("l1"))
    depot.ouvrir_session("l1", session("s1"))
    depot.inscrire(replace(AWA, email="jamais@exemple.sn"), lien("l2"))
    depot.purger(DEBUT + timedelta(days=6))
    assert len(lire(base, "SELECT id FROM utilisateurs")) == 2
    assert lire(base, "SELECT * FROM liens_connexion") == []
    depot.purger(DEBUT + timedelta(days=7, seconds=1))
    assert lire(base, "SELECT email FROM utilisateurs") == [("awa@exemple.sn",)]
    assert len(lire(base, "SELECT * FROM profils")) == 1
    assert depot.utilisateur("s1", DEBUT + timedelta(days=8)) is not None
    depot.purger(DEBUT + timedelta(days=31))
    assert lire(base, "SELECT * FROM sessions") == []
    assert len(lire(base, "SELECT * FROM utilisateurs")) == 1

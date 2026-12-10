import csv
from datetime import date
from pathlib import Path

import pytest
from jobbip.matching import Offre, Profil, annees, cle, contrat_offre, diplome, metiers, score

JOUR = date(2026, 12, 10)
ANNONCES = list(csv.DictReader(open(Path(__file__).parent / "annonces.csv", encoding="utf-8"), delimiter=";"))


def test_metiers_reconnus_dans_les_vraies_annonces():
    rates = []
    for a in ANNONCES:
        lu, attendu = set(metiers(a["titre"])), set(a["metiers_attendus"].split())
        if not (lu & attendu if attendu else not lu):
            rates.append(a["titre"])
    assert len(rates) <= len(ANNONCES) * 0.05, rates


@pytest.mark.parametrize("texte, niveau", [
    ("Diplôme de niveau BAC + 5 en Informatique ;\nla liste de tous les diplômes, y compris le Baccalauréat", 5),
    ("Master exigé\nJoindre les copies des diplômes (Bac, Licence, Master)", 5),
    ("Bac+2 minimum ou Licence", 2),
    ("Être titulaire du baccalauréat ; une licence est un avantage", 0),
])
def test_pieces_a_fournir_ne_sont_pas_le_diplome_exige(texte, niveau):
    assert diplome(texte) == niveau


@pytest.mark.parametrize("titre, lus", [
    ("Recrutement opérateur d'enrôlement", []),
    ("Recrutements chauffeurs véhiculés", ["transport"]),
    ("Chargé(e) de recrutement", ["rh"]),
    ("Responsable recrutement et paie", ["rh"]),
])
def test_recrutement_dans_un_titre_n_est_pas_un_metier_rh(titre, lus):
    assert metiers(titre) == lus


@pytest.mark.parametrize("titre, lus", [
    ("Agents commerciaux de terrain", ["commercial"]), ("GÉRANTE DE BOUTIQUE", ["commercial"]),
    ("cherche serveuse pour la nuit", ["restauration"]), ("OFFRE D’EMPLOI – WEBMASTER", ["informatique"]),
    ("TARO Services recrute des agents d'entretien", ["nettoyage"]), ("Ménagère / agent d’entretien", ["nettoyage"]),
    ("Recrutement nounous expérimentées", ["personnel_maison"]), ("Garde d’enfant – Saly", ["personnel_maison"]),
    ("GOUVERNANTE: POSTE LOGÉ", ["personnel_maison"]),
    ("MAÎTRESSE DE MATERNELLE MAÎTRISANT MONTESSORI", ["enseignement"]),
    ("Gestionnaire de locaux commerciaux", []), ("Offre d'emploi", []),
])
def test_mots_courants_des_petites_annonces(titre, lus):
    assert metiers(titre) == lus


def test_its_n_est_pas_de_l_informatique():
    assert metiers("Ingénieurs des travaux statistiques (ITS)") == []
    assert metiers("Responsable IT") == ["informatique"]


@pytest.mark.parametrize("texte, ans, bac", [
    ("Minimum 5 ans d'expérience en Java, Bac+5", 5, 5),
    ("au moins trois (3) années d'expérience, titulaire d'une Licence", 3, 3),
    ("Une expérience similaire de 02 ans est souhaitée", 2, None),
    ("Entreprise créée il y a 20 ans, recrute", None, None),
    ("âgé de 25 à 40 ans", None, None),
    ("expérience professionnelle d'au moins 5 ans", 5, None),
    ("Expérience de 5 années dans un poste similaire", 5, None),
    ("Justifier d’une expérience d’au moins trois (03) ans", 3, None),
    ("Expérience : 3 à 5 ans", 3, None),
    ("2 à 3 années d'expérience", 2, None),
    ("5 ans minimum d'expérience", 5, None),
    ("une année d'expérience", 1, None),
    ("Au moins 4 ans d'expérience en logistique, dont au moins 2 ans en ONG", 4, None),
    ("Expérience d’au moins 7 ans dans l’employabilité ;\nExpérience d’au moins 3 ans dans la coordination", 7, None),
    ("Diplôme d’ingénieur (Bac+5)\n7 à 10 ans d’expérience professionnelle", 7, 5),
    ("Aucune expérience professionnelle n’est exigée. Un stage est un atout.", 0, None),
    ("Expérience exigée. CDD de 2 ans", None, None),
    ("Forte de 20 ans d'expérience, notre société recrute", None, None),
    ("Fort d'une expérience de 5 ans, vous maîtrisez Excel", 5, None),
    ("Expérience :\n5 ans minimum", 5, None),
    ("2 ans min. d'expérience", 2, None),
    ("Expérience souhaitée, être âgé de 25 à 40 ans", None, None),
    ("Expérience souhaitée. Âge : 25 à 40 ans", None, None),
])
def test_experience_et_diplome(texte, ans, bac):
    assert (annees(texte), diplome(texte)) == (ans, bac)


def test_offre_expiree_ou_autre_metier_eliminee():
    p = Profil("Chauffeur", ["transport"], "Dakar", ["cdd", "cdi"], 5)
    assert score(p, Offre("Chauffeur", ville="Dakar", limite=date(2026, 12, 9)), JOUR)[0] is None
    assert score(p, Offre("Stagiaire comptable", ville="Dakar"), JOUR)[0] is None
    assert score(p, Offre("Chauffeur", ville="Dakar"), JOUR)[0] >= 70


def test_trop_d_experience_demandee_ne_bipe_pas():
    p = Profil("Dev", ["informatique"], "Dakar", ["cdd", "cdi"], 1, 5)
    o = Offre("Développeur Java", ville="Dakar", type="CDI", texte="7 ans d'expérience exigés")
    assert score(p, o, JOUR)[0] < 70


@pytest.mark.parametrize("texte, bipe", [
    ("4 ans d'expérience", True), ("5 ans d'expérience", False), ("Bac+3", True), ("Bac+5", False),
])
def test_deux_ans_ou_deux_niveaux_d_ecart_ne_bipent_pas(texte, bipe):
    p = Profil("Chauffeur", ["transport"], "Dakar", ["cdi"], 3, 2)
    assert (score(p, Offre("Chauffeur", ville="Dakar", type="CDI", texte=texte + "\n3 ans d'expérience"), JOUR)[0] >= 70) == bipe


def test_contrat_lu_dans_le_texte():
    assert contrat_offre(Offre("Comptable", texte="Lieu : Dakar\nType de Contrat : durée indéterminée")) == "cdi"
    assert contrat_offre(Offre("Comptable", texte="Gérer les CDD et les stages")) is None
    assert contrat_offre(Offre("Commercial", type="Indépendant (commission)")) == "freelance"


def test_doublons_seulement_si_meme_entreprise():
    a, b = Offre("Stagiaire comptable", entreprise="A"), Offre("Stagiaire comptable", entreprise="B")
    assert cle(a) != cle(b)
    assert cle(a) == cle(Offre("STAGIAIRE COMPTABLE", entreprise="a", ville="Dakar"))

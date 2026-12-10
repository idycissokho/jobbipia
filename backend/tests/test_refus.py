import pytest
from jobbip.refus import critere_interdit


@pytest.mark.parametrize("texte, motif", [
    ("* Être non mariée.", "situation de famille"),
    ("Être célibataire et disponible", "situation de famille"),
    ("Femme sans enfant à charge", "situation de famille"),
    ("* Avoir une beauté physique et une présentation soignée.", "physique"),
    ("Physique agréable exigé", "physique"),
    ("Bonne apparence physique", "physique"),
    ("Nous cherchons une jolie fille pour l'accueil", "physique"),
])
def test_critere_interdit_reconnu(texte, motif):
    assert critere_interdit("Poste à Dakar.\n" + texte) == motif


@pytest.mark.parametrize("texte", [
    "Bonne condition physique exigée",
    "Aptitude physique au port de charges",
    "Bonne présentation et sens de l'accueil",
    "Vente de produits de beauté",
    "Le CV doit indiquer : nationalité, situation matrimoniale",
    "Ouvert à tous, mariés ou célibataires",
    "Homme célibataire cherche une femme de ménage",
    "Candidatures étudiées sans distinction de situation de famille ni d'apparence physique",
    "Recrutement sans discrimination : célibataire, marié, handicap",
    "",
])
def test_annonce_normale_gardee(texte):
    assert critere_interdit(texte) is None

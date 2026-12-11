"""Une offre n'est gardée que si ses informations sont confirmées par l'annonce."""

from datetime import date

import pytest

from jobbip.controle import anomalies, limite_confirmee
from jobbip.matching import Offre

LIMITE = "Date limite : 23 décembre 2026"


def offre(texte: str = LIMITE, entreprise: str = "Exemple", ville: str = "Dakar", limite: date | None = None) -> Offre:
    return Offre("Chauffeur", entreprise, ville, limite or date(2026, 12, 23), "CDD", "https://exemple.sn/1", texte)


@pytest.mark.parametrize(
    "texte",
    [
        "Date limite : mercredi 23 décembre 2026 à 17 h.",
        "Date limite :\n23 décembre 2026",
        "Date limite de candidature : 23/12/2026",
        "Date de clôture des candidatures : 23 décembre 2026",
        "Envoyer un CV à rh@exemple.sn avec l'objet « Chauffeur » avant le 23 décembre 2026.",
        "Transmettre le CV au plus tard le mercredi 23 décembre 2026 via le lien de l'offre",
        "Envoyez votre CV avant le 23/12/26",
        "Candidatures ouvertes jusqu'au 23 décembre",
        "Prise de poste au plus tard le 4 janvier 2027.\nDate limite : 23 décembre 2026",
    ],
)
def test_date_limite_ecrite_dans_l_annonce(texte: str) -> None:
    assert anomalies(offre(texte)) == []
    assert limite_confirmee(offre(texte))


@pytest.mark.parametrize(
    "texte",
    [
        "",
        "Pas de date limite fixe : le recrutement se fait en continu.",
        "Prise de poste au plus tard le 23 décembre 2026",
        "Contrat jusqu'au 23 décembre 2026",
        "Rémunération jusqu'à 150 000 F CFA",
        "Date limite : dès que possible",
    ],
)
def test_date_ajoutee_par_le_site_jamais_confirmee(texte: str) -> None:
    assert anomalies(offre(texte)) == []
    assert not limite_confirmee(offre(texte))


@pytest.mark.parametrize(
    "texte",
    [
        "Date limite : 2026-12-15",
        "Deadline: December 15, 2026",
        "Envoyez votre CV avant vendredi 15",
        "Closing date for applications: 15 Dec 2026",
    ],
)
def test_date_presente_mais_illisible_ecartee(texte: str) -> None:
    """Dire « non précisée » serait faux : l'annonce donne une date."""
    assert anomalies(offre(texte)) == ["date limite illisible"]


@pytest.mark.parametrize(
    "texte",
    [
        "Date limite : 15 décembre 2026",
        "Date limite : 23 décembre 2025",
        "Envoyez votre CV avant le 16/12/26",
        "Date limite : 23 décembre 2026\nClôture des candidatures le 20 décembre 2026",
    ],
)
def test_date_limite_contradictoire_ecartee(texte: str) -> None:
    assert anomalies(offre(texte)) == ["date limite contradictoire"]


def test_date_absente_du_site_laissee_au_controle_des_champs_obligatoires() -> None:
    o = offre("")
    o.limite = None
    assert anomalies(o) == []


@pytest.mark.parametrize("nom", ["Particulier", "Confidentiel", " Le Directeur Général ", "Entreprise", "N/A"])
def test_entreprise_sans_vrai_nom_ecartee(nom: str) -> None:
    assert anomalies(offre(entreprise=nom)) == ["entreprise sans vrai nom"]


@pytest.mark.parametrize("nom", ["Groupe LOCASEN", "Entreprise Sylla", "Sama Mbey (myAgro)", "Confidentiel Conseil"])
def test_vrai_nom_d_entreprise_garde(nom: str) -> None:
    assert anomalies(offre(entreprise=nom)) == []


@pytest.mark.parametrize(
    ("ligne", "ville", "ecartee"),
    [
        ("Lieu : Thiès", "Dakar", True),
        ("Lieu de travail : Thiès ou Dakar", "Dakar", False),
        ("Localisation : Plateau", "Dakar", False),
        ("Lieu de l'entretien : Thiès", "Dakar", False),
        ("Ville : Thiès", "thies", False),
        ("Lieu : Dakar", "Thiaroye", False),
    ],
)
def test_ville_contradictoire(ligne: str, ville: str, ecartee: bool) -> None:
    attendu = ["ville contradictoire"] if ecartee else []
    assert anomalies(offre(f"{LIMITE}\n{ligne}", ville=ville)) == attendu


def test_annonce_qui_demande_de_l_argent_ecartee() -> None:
    assert anomalies(offre(f"{LIMITE}\nFrais de dossier : 5 000 FCFA")) == ["demande d'argent"]

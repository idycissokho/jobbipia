"""F29 : avant tout envoi à l'IA, le code retire ce qui identifie la personne (ADR 0007)."""

import re

import pytest

from jobbip.domaine.cv import anonymiser
from tests.cv_exemples import (
    CV_CLASSIQUE,
    CV_DEUX_COLONNES,
    CV_ETIQUETTES,
    CV_SANS_SECTIONS,
    PERSONNEL_CLASSIQUE,
    PERSONNEL_DEUX_COLONNES,
    PERSONNEL_ETIQUETTES,
)


@pytest.mark.parametrize(
    ("cv", "personnel"), [(CV_CLASSIQUE, PERSONNEL_CLASSIQUE), (CV_ETIQUETTES, PERSONNEL_ETIQUETTES)]
)
def test_rien_de_ce_qui_identifie_ne_reste(cv: str, personnel: list[str]) -> None:
    texte = anonymiser(cv)
    assert texte is not None
    for donnee in personnel:
        assert donnee.lower() not in texte.lower(), donnee
    assert not re.search(r"@|https?:|www\.|\d{2}[ .]?\d{2}[ .]?\d{2}[ .]?\d{2}", texte)


def test_le_parcours_reste() -> None:
    texte = anonymiser(CV_CLASSIQUE)
    assert texte is not None
    for utile in ("Commerciale terrain", "2023 - 2025", "40 clients", "Bac G", "Excel", "permis B", "wolof"):
        assert utile in texte, utile


def test_les_sections_gardees_seulement() -> None:
    texte = anonymiser(CV_ETIQUETTES)
    assert texte is not None
    assert "Agent de quai" in texte and "Licence en logistique" in texte and "SAP" in texte and "pulaar" in texte
    assert "Football" not in texte  # centres d'intérêt : rien à y prendre, et parfois une religion


def test_ce_qui_est_retire_est_marque() -> None:
    texte = anonymiser(CV_CLASSIQUE)
    assert texte is not None
    assert "[nom retiré]" in texte  # « Mme Ndiaye », « Awa était chargée »


def test_les_annees_ne_sont_pas_prises_pour_un_numero() -> None:
    texte = anonymiser("EXPÉRIENCE\n2019-2021 Caissière\n2015 - 2019 Vendeuse\n")
    assert texte is not None and "2019-2021" in texte and "2015 - 2019" in texte


def test_sans_section_reconnue_rien_ne_part() -> None:
    assert anonymiser(CV_SANS_SECTIONS) is None
    assert anonymiser("") is None


def test_le_texte_envoye_est_borne() -> None:
    texte = anonymiser("EXPÉRIENCE\n" + "Vendeuse au marché Sandaga. " * 2000)
    assert texte is not None and len(texte) <= 6000


def test_le_nom_dans_une_colonne_de_cote_ne_part_pas() -> None:
    texte = anonymiser(CV_DEUX_COLONNES)
    assert texte is not None
    for donnee in PERSONNEL_DEUX_COLONNES:
        assert donnee.lower() not in texte.lower(), donnee
    assert "Comptable, Exemple Audit" in texte


def test_un_nom_en_minuscules_est_retrouve_par_son_mail() -> None:
    cv = "EXPÉRIENCE\nVendeuse, Boutique Exemple. Khady a ouvert la boutique.\nLANGUES\nWolof\nkhady.ndiaye@exemple.sn"
    texte = anonymiser(cv)
    assert texte is not None and "khady" not in texte.lower() and "ndiaye" not in texte.lower()


def test_lintitule_du_poste_nest_pas_pris_pour_un_nom() -> None:
    cv = "Aminata Diop\nComptable Confirmée\nEXPÉRIENCE\nComptable chez Exemple Audit, 2019-2023\n"
    texte = anonymiser(cv)
    assert texte is not None
    assert "Comptable chez Exemple Audit" in texte and "Aminata" not in texte


def test_un_poste_en_majuscules_dans_len_tete_reste_dans_le_parcours() -> None:
    cv = "AWA SECK\nCOMMERCIAL TERRAIN\nEXPÉRIENCE\nCommercial terrain, Exemple SARL, 2020-2024\n"
    texte = anonymiser(cv)
    assert texte is not None
    assert "Commercial terrain, Exemple SARL" in texte and "seck" not in texte.lower()


def test_les_mots_courants_ne_suppriment_pas_une_experience() -> None:
    cv = (
        "EXPÉRIENCE\nDéveloppeur web et mobile (React Native), Exemple Tech, 2021-2024\n"
        "Téléconseiller, centre de contact Exemple, 2019-2021\nMaintenance du réseau, rue des ateliers\n"
    )
    texte = anonymiser(cv)
    assert texte is not None
    assert "web et mobile" in texte and "centre de contact" in texte


def test_les_dates_restent_et_ne_sont_pas_des_numeros() -> None:
    texte = anonymiser(CV_DEUX_COLONNES)
    assert texte is not None
    assert "01/09/2018 – 30/06/2023" in texte and "ASP.NET" in texte
    texte = anonymiser("EXPÉRIENCE\nCaissière, 09/2018 - 06/2023\n")
    assert texte is not None and "09/2018 - 06/2023" in texte


def test_une_date_seule_ou_une_naissance_dans_le_parcours_est_retiree() -> None:
    cv = "EXPÉRIENCE\nCaissière, 2019-2021\n12/03/1998\nNée le 12 mars 1998 à Thiès\nTél : 77 000 00 00\n"
    texte = anonymiser(cv)
    assert texte is not None
    assert "1998" not in texte and "Tél" not in texte and "Caissière" in texte


def test_un_nom_sur_deux_lignes_ou_suivi_du_metier_est_retrouve() -> None:
    for entete in ("FATOU\nDIOP\nComptable", "Fatou Diop – Comptable", "Fatou Diop | Comptable"):
        cv = entete + "\nEXPÉRIENCE\nComptable, Exemple Audit, 2019-2023. Fatou Diop a tenu la paie.\n"
        texte = anonymiser(cv)
        assert texte is not None, entete
        assert "fatou" not in texte.lower() and "diop" not in texte.lower(), entete
        assert "Exemple Audit" in texte


def test_une_adresse_sans_etiquette_ne_part_pas() -> None:
    cv = "EXPÉRIENCE\nCaissière, Exemple SARL, 2019-2021\nSicap Liberté 2 Villa 1234 Dakar\nCité Keur Gorgui, lot 12\n"
    texte = anonymiser(cv)
    assert texte is not None
    assert "1234" not in texte and "Keur Gorgui" not in texte and "Caissière" in texte

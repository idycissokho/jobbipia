"""F29 : avant tout envoi à l'IA, le code retire ce qui identifie la personne (ADR 0007)."""

import re

import pytest

from jobbip.domaine.cv import anonymiser
from tests.cv_exemples import (
    CV_CLASSIQUE,
    CV_ETIQUETTES,
    CV_SANS_SECTIONS,
    PERSONNEL_CLASSIQUE,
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

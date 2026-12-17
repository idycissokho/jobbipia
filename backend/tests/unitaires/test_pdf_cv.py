"""F29 : le texte d'un CV en PDF, lu en mémoire ; un scan ou un faux PDF est refusé."""

import pytest

from jobbip.cv.pdf import texte_du_pdf
from jobbip.domaine.cv import TAILLE_MAX, CVRefuse
from tests.cv_exemples import CV_CLASSIQUE, pdf, pdf_bombe, pdf_sans_texte


def test_le_texte_dun_pdf_tape() -> None:
    texte = texte_du_pdf(pdf(CV_CLASSIQUE))
    assert "EXPÉRIENCES PROFESSIONNELLES" in texte
    assert "Commerciale terrain, Exemple SARL" in texte


@pytest.mark.parametrize(
    ("octets", "raison"),
    [
        (pdf_sans_texte(), "scan"),
        (b"\x89PNG\r\n\x1a\n" + b"0" * 500, "pas_pdf"),
        (b"%PDF-1.4\n" + b"n'importe quoi" * 50, "illisible"),
        (b"%PDF-1.4\n" + b"0" * TAILLE_MAX, "trop_lourd"),
        (b"", "pas_pdf"),
    ],
)
def test_ce_qui_ne_se_lit_pas_est_refuse(octets: bytes, raison: str) -> None:
    with pytest.raises(CVRefuse) as refus:
        texte_du_pdf(octets)
    assert refus.value.raison == raison


def test_un_pdf_qui_se_decompresse_a_linfini_est_refuse() -> None:
    octets = pdf_bombe()
    assert len(octets) < 100_000
    with pytest.raises(CVRefuse) as refus:
        texte_du_pdf(octets)
    assert refus.value.raison == "illisible"

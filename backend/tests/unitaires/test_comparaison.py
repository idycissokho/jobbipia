"""Ce que tu as, ce qui te manque, et ce que l'annonce ne dit pas : sans rien inventer."""

from dataclasses import replace
from datetime import date

import pytest

from jobbip.domaine.comparaison import comparer
from jobbip.domaine.comptes import Criteres
from jobbip.domaine.offres import OffreActive

JOUR = date(2026, 12, 11)
AWA = Criteres(
    prenom="Awa",
    metiers=("comptabilite",),
    ville="Dakar",
    contrats=("cdi", "cdd"),
    annees=3,
    diplome=3,
    seuil=70,
)
OFFRE = OffreActive(
    id=1,
    lien="https://exemple.sn/1",
    source="Liggeybi",
    titre="Comptable",
    entreprise="Exemple",
    ville="Dakar",
    contrat="cdi",
    metiers=("comptabilite",),
    annees=3,
    diplome=3,
    date_limite=date(2026, 12, 20),
)


def test_tout_correspond() -> None:
    c = comparer(AWA, OFFRE, JOUR)
    assert c is not None
    assert c.score == 100
    assert c.tu_as == ("Ton métier", "Dakar", "CDI", "3 ans d'expérience", "Bac+3")
    assert (c.il_manque, c.a_verifier) == ((), ())


def test_ce_que_l_annonce_demande_en_plus_manque() -> None:
    c = comparer(replace(AWA, annees=1, diplome=0), replace(OFFRE, annees=5, diplome=5), JOUR)
    assert c is not None
    assert c.il_manque == ("5 ans d'expérience demandés", "Bac+5 demandé")
    assert c.a_verifier == ()
    assert c.score < 70


def test_ce_que_l_annonce_ne_dit_pas_est_a_verifier_et_ne_manque_pas() -> None:
    c = comparer(AWA, replace(OFFRE, annees=None, diplome=None), JOUR)
    assert c is not None
    assert c.il_manque == ()
    assert c.a_verifier == ("Expérience : non précisée", "Diplôme : non précisé")
    assert not any("expérience" in x for x in c.tu_as)


def test_un_diplome_que_la_personne_n_a_pas_indique_est_a_verifier() -> None:
    c = comparer(replace(AWA, diplome=None), OFFRE, JOUR)
    assert c is not None
    assert c.il_manque == ()
    assert c.a_verifier == ("Bac+3 demandé",)


@pytest.mark.parametrize(
    ("annees", "attendu"), [(0, "Débutant accepté"), (1, "1 an d'expérience"), (2, "2 ans d'expérience")]
)
def test_experience_en_toutes_lettres(annees: int, attendu: str) -> None:
    c = comparer(AWA, replace(OFFRE, annees=annees), JOUR)
    assert c is not None and attendu in c.tu_as


@pytest.mark.parametrize(("niveau", "attendu"), [(-1, "BFEM"), (0, "Bac"), (2, "Bac+2")])
def test_diplome_en_toutes_lettres(niveau: int, attendu: str) -> None:
    c = comparer(AWA, replace(OFFRE, diplome=niveau), JOUR)
    assert c is not None and c.tu_as[-1] == attendu


def test_sans_aucun_diplome_le_bfem_manque() -> None:
    c = comparer(replace(AWA, diplome=-2), replace(OFFRE, diplome=-1), JOUR)
    assert c is not None and c.il_manque == ("BFEM demandé",)


def test_rien_n_est_deduit_du_titre() -> None:
    """« Directeur » fait baisser le score, mais ce chauffeur n'a pas un poste à responsabilité."""
    offre = replace(OFFRE, titre="Chauffeur du Directeur Général", annees=None)
    c = comparer(replace(AWA, annees=0), offre, JOUR)
    assert c is not None and c.a_verifier == ("Expérience : non précisée",)


@pytest.mark.parametrize(
    "offre",
    [
        replace(OFFRE, metiers=("transport",)),
        replace(OFFRE, ville="Thiès"),
        replace(OFFRE, contrat="stage"),
        replace(OFFRE, date_limite=date(2026, 12, 10)),
    ],
)
def test_une_offre_hors_des_criteres_n_est_pas_comparee(offre: OffreActive) -> None:
    assert comparer(AWA, offre, JOUR) is None


def test_sans_ville_tout_le_senegal_convient() -> None:
    c = comparer(replace(AWA, ville=None), replace(OFFRE, ville="Thiès"), JOUR)
    assert c is not None and "Thiès" in c.tu_as


def test_les_metiers_de_la_base_comptent_meme_si_le_code_ne_les_lit_pas() -> None:
    assert comparer(AWA, replace(OFFRE, titre="Agent de quai"), JOUR) is not None

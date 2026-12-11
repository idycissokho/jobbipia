"""Une annonce lue d'avance donne exactement le même score."""
import csv
import itertools
from datetime import date
from pathlib import Path

import pytest
from jobbip.matching import EXPRESSIONS, Faits, Lexique, Offre, Profil, lire, score

JOUR = date(2026, 12, 10)
ANNONCES = list(csv.DictReader(open(Path(__file__).parent / "annonces.csv", encoding="utf-8"), delimiter=";"))
TEXTES = ["", "5 ans d'expérience exigés, Bac+5", "Débutants acceptés. Licence", "Type de contrat : CDD\n2 ans d'expérience"]
CONTRATS = ["cdi", "cdd", "stage"]


@pytest.mark.parametrize("annees, diplome", [(0, None), (2, 0), (10, 5)])
def test_le_score_ne_change_pas(annees, diplome):
    compares = 0
    for a, texte, contrat in itertools.product(ANNONCES, TEXTES, [None, "CDI", "Stage"]):
        o = Offre(a["titre"], "Exemple", "Dakar", type=contrat, texte=texte)
        p = Profil("Awa", a["metiers_attendus"].split(), "Dakar", CONTRATS, annees, diplome)
        sans_texte = Offre(o.titre, o.entreprise, o.ville)
        attendu = score(p, o, JOUR)
        assert score(p, sans_texte, JOUR, lire(o)) == attendu
        compares += attendu[0] is not None
    assert compares > 100


def test_les_mots_ajoutes_au_dictionnaire_comptent():
    o = Offre("Agent de quai", "Exemple", "Dakar", type="CDI")
    p = Profil("Awa", ["logistique"], "Dakar", CONTRATS)
    assert score(p, o, JOUR)[0] is None
    faits = lire(o, Lexique({**EXPRESSIONS, "agent de quai": "logistique"}))
    assert faits == Faits(["logistique"], "cdi", None, None, None)
    assert score(p, o, JOUR, faits)[0] == 87

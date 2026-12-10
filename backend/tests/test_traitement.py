import csv
from datetime import date

import pytest
from jobbip.traitement import COLONNES, ecrire, traiter

JOUR = date(2026, 12, 10)


def annonce(n, **k):
    return {**dict(site="Senjob", titre="Chauffeur", entreprise="Exemple", ville="Dakar", limite="2026-12-24", type="CDD",
                   lien=f"https://exemple.sn/{n}", texte="", lue_le="2026-12-10"), **k}


def test_une_annonce_devient_une_ligne_claire():
    (l,), ecartees = traiter([annonce(1, titre="  Aide   comptable ", ville="thies", type=None,
                              texte="Type de contrat : Contrat à Durée Déterminée (CDD)\nBac+2 minimum\n3 ans d'expérience")], JOUR)
    assert list(l) == COLONNES and not ecartees
    assert [l[c] for c in COLONNES[1:10]] == [
        "prête", "Aide comptable", "comptabilite", "Exemple", "Thiès", "cdd", 3, "Bac+2", "2026-12-24"]


@pytest.mark.parametrize("champ, vide, manque", [
    ("titre", "Opérateur radio", "metiers"), ("entreprise", "", "entreprise"), ("ville", " ", "ville"),
    ("type", None, "contrat"), ("limite", None, "date_limite"),
])
def test_une_offre_incomplete_n_entre_pas_dans_le_tableau(champ, vide, manque):
    lignes, ecartees = traiter([annonce(1, **{champ: vide})], JOUR)
    assert lignes == [] and [m for _, m in ecartees] == [[manque]]


def test_experience_et_diplome_non_precises_ne_bloquent_pas():
    (l,), _ = traiter([annonce(1)], JOUR)
    assert (l["statut"], l["experience_ans"], l["diplome"]) == ("prête", "", "")


def test_statuts():
    r, _ = traiter([annonce(1, limite="2026-12-09"), annonce(3, entreprise="A"),
                    annonce(4, entreprise="a", site="Liggeybi")], JOUR)
    assert [(l["statut"], l["lien"][-1]) for l in r] == [("prête", "3"), ("doublon", "4"), ("expirée", "1")]


def test_csv_relu_sans_perte_ni_formule(tmp_path):
    f = tmp_path / "offres.csv"
    ecrire(traiter([annonce(1, titre='=1+1 Chauffeur ; "poids lourd"')], JOUR)[0], f)
    l, = csv.DictReader(open(f, encoding="utf-8-sig"), delimiter=";")
    assert l["titre"] == '1+1 Chauffeur ; "poids lourd"' and l["ville"] == "Dakar"


def test_critere_discriminatoire_n_entre_pas_dans_le_tableau():
    lignes, ecartees = traiter([annonce(1, texte="Être non mariée."), annonce(2, entreprise="B")], JOUR)
    assert [l["lien"][-1] for l in lignes] == ["2"]
    assert [m for _, m in ecartees] == [["critère interdit (situation de famille)"]]


@pytest.mark.parametrize("champ, texte, ecartee", [
    ("CDD", "Le résumé affiche CDD, mais CDI dans le texte. Le contrat doit être confirmé avant publication.", True),
    ("CDD", "Nature Contrat : Prestations de Services", True),
    ("CDI", "Type de contrat : CDD de 6 mois", True),
    ("CDD", "Nous recrutons un chauffeur en CDI à Dakar", True),
    ("CDD", "Type de contrat : CDD", False),
    ("CDD", "Possibilité d'embauche en CDI à la fin", False),
    ("CDD", "CDD de 6 mois pouvant devenir un CDI", False),
    ("Stage", "Type de contrat : Stage de 6 mois, avec possibilité d'embauche en CDD", False),
    ("CDI", "Indiquer le type de contrat pour chaque expérience (CDD, CDI, Stage, etc.)", False),
    ("CDI", "Type de contrat : temps plein", False),
    ("CDD", "Gérer les contrats CDI du personnel", False),
    (None, "Type de contrat : CDI", False),
])
def test_contrat_contradictoire_ecarte(champ, texte, ecartee):
    _, ecartees = traiter([annonce(1, type=champ, texte=texte)], JOUR)
    assert [m for _, m in ecartees] == ([["contrat contradictoire"]] if ecartee else [])

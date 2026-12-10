import csv
from datetime import date

from jobbip.traitement import COLONNES, ecrire, traiter

JOUR = date(2026, 12, 10)


def annonce(n, **k):
    return {**dict(site="Senjob", titre="Chauffeur", entreprise="", ville="Dakar", limite="2026-12-24", type=None,
                   lien=f"https://exemple.sn/{n}", texte="", lue_le="2026-12-10"), **k}


def test_une_annonce_devient_une_ligne_claire():
    l, = traiter([annonce(1, titre="  Aide   comptable ", entreprise="Exemple", ville="thies",
                          texte="Type de contrat : Contrat à Durée Déterminée (CDD)\nBac+2 minimum\n3 ans d'expérience")], JOUR)
    assert list(l) == COLONNES
    assert [l[c] for c in COLONNES[1:11]] == [
        "prête", "Aide comptable", "comptabilite", "Exemple", "Thiès", "cdd", 3, "Bac+2", "2026-12-24", ""]


def test_statuts():
    r = traiter([annonce(1, limite="2026-12-09"), annonce(2, titre="Opérateur radio"),
                 annonce(3, entreprise="A"), annonce(4, entreprise="a", site="Liggeybi")], JOUR)
    assert [(l["statut"], l["lien"][-1]) for l in r] == [
        ("prête", "3"), ("à compléter", "2"), ("doublon", "4"), ("expirée", "1")]


def test_entreprise_inconnue_doublon_signale_mais_garde():
    r = traiter([annonce(1), annonce(2, entreprise="A")], JOUR)
    assert [l["statut"] for l in r] == ["prête", "prête"]
    flou = next(l for l in r if not l["entreprise"])
    assert "doublon possible" in flou["a_verifier"]


def test_csv_relu_sans_perte_ni_formule(tmp_path):
    f = tmp_path / "offres.csv"
    ecrire(traiter([annonce(1, titre='=1+1 Chauffeur ; "poids lourd"')], JOUR), f)
    l, = csv.DictReader(open(f, encoding="utf-8-sig"), delimiter=";")
    assert l["titre"] == '1+1 Chauffeur ; "poids lourd"' and l["ville"] == "Dakar"

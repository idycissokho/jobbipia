"""Collecteur Liggeybi, sur des copies réduites de ses pages (tests/fixtures/liggeybi)."""

import re
from collections.abc import Callable
from pathlib import Path

import pytest

from jobbip.collecte.liggeybi import Liggeybi

PAGES = Path(__file__).parents[1] / "fixtures" / "liggeybi"


def page(nom: str) -> str:
    return (PAGES / nom).read_text(encoding="utf-8")


@pytest.fixture
def liggeybi() -> Liggeybi:
    return Liggeybi()


def test_lit_seulement_les_listes_d_emploi_et_de_stage(liggeybi: Liggeybi) -> None:
    # Le site n'a pas de pages suivantes : ces deux listes montrent les dernières offres.
    assert liggeybi.racine == "https://liggeybi.com"
    assert tuple(liggeybi.pages) == ("/offre-demploi", "/stage")


def test_liste_d_emploi_donne_des_liens_absolus(liggeybi: Liggeybi) -> None:
    annonces = liggeybi.liste("/offre-demploi", page("liste_emploi.html"))
    assert [a["lien"] for a in annonces] == [
        "https://liggeybi.com/offre/agents-du-service-a-la-clientele",
        "https://liggeybi.com/offre/stagiaire-en-partenariats",
        "https://liggeybi.com/offre/chauffeur-charge-e-du-service-aux-clients",
    ]
    assert all(a["site"] == "Liggeybi" and "type" not in a for a in annonces)


def test_les_offres_de_la_page_stage_ont_le_contrat_stage(liggeybi: Liggeybi) -> None:
    annonces = liggeybi.liste("/stage", page("liste_stage.html"))
    assert len(annonces) == 3
    assert {a["type"] for a in annonces} == {"Stage"}


def test_jamais_de_lien_de_cv_de_profil_ou_d_un_autre_site(liggeybi: Liggeybi) -> None:
    h = (
        '<a href="/creer-cv">CV</a><a href="/candidat/profil">Moi</a><a href="/recruteur/offre/1">R</a>'
        '<a href="https://ailleurs.sn/offre/x">X</a><a href="//ailleurs.sn/offre/y">Y</a>'
        '<a href="/offre/">vide</a><a href="/offre/a/cv">sous-page</a><a href="/offre/vrai?ref=1">ok</a>'
        '<a href="https://liggeybi.com/offre/absolu">ok</a><a href="/offre/vrai">doublon</a>'
    )
    assert [a["lien"] for a in liggeybi.liste("/offre-demploi", h)] == [
        "https://liggeybi.com/offre/vrai",
        "https://liggeybi.com/offre/absolu",
    ]
    assert "creer-cv" not in str(liggeybi.liste("/offre-demploi", page("liste_emploi.html")))


ATTENDUE = {
    "titre": "Stagiaire en partenariats",
    "entreprise": "UNOPS",
    "ville": "Dakar",
    "limite": "2026-12-25",
    "type": "Stage",
}


def test_fiche_avec_bloc_jobposting(liggeybi: Liggeybi) -> None:
    fiche = liggeybi.fiche(page("fiche_jsonld.html"))
    assert fiche is not None
    assert {k: v for k, v in fiche.items() if k != "texte"} == ATTENDUE
    assert fiche["texte"].startswith("Description\nLe Bureau multi-pays")
    assert "<" not in fiche["texte"] and "&amp;" not in fiche["texte"]


def test_sans_bloc_jobposting_la_fiche_est_lue_dans_la_page(liggeybi: Liggeybi) -> None:
    # Certaines fiches n'ont pas de JSON-LD : on lit les champs affichés, et le résultat est le même.
    avec = page("fiche_jsonld.html")
    sans = re.sub(r'(?s)<script type="application/ld\+json">.*?</script>', "", avec)
    assert "ld+json" not in sans
    assert liggeybi.fiche(sans) == liggeybi.fiche(avec)


def test_fiche_sans_bloc_jobposting_reelle(liggeybi: Liggeybi) -> None:
    fiche = liggeybi.fiche(page("fiche_sans_jsonld.html"))
    assert fiche is not None
    assert {k: v for k, v in fiche.items() if k != "texte"} == {
        "titre": "Stagiaire Marketing & Communication",
        "entreprise": "Paps",
        "ville": "Dakar",
        "limite": "2026-12-10",
        "type": "Stage",
    }
    assert fiche["texte"].endswith("selon le calendrier éditorial")


def champs(lieu: str = "Dakar", limite: str = "10 décembre 2026", entreprise: str = "Paps") -> str:
    return (
        '<div id="seo-shell"><h1>Comptable</h1><ul>'
        f"<li><strong>Entreprise :</strong> {entreprise}</li><li><strong>Lieu :</strong> {lieu}</li>"
        f"<li><strong>Date limite :</strong> {limite}</li></ul><article><p>Bac+3</p></article></div>"
    )


def test_ville_avant_la_virgule_et_valeurs_absentes_laissees_vides(liggeybi: Liggeybi) -> None:
    fiche = liggeybi.fiche(champs(lieu="Thiès, Sénégal", entreprise=""))
    assert fiche == {
        "titre": "Comptable",
        "entreprise": "",
        "ville": "Thiès",
        "limite": "2026-12-10",
        "type": None,
        "texte": "Bac+3",
    }


@pytest.mark.parametrize(
    ("limite", "attendue"),
    [("1er janvier 2027", "2027-01-01"), ("15 fevrier 2027", "2027-02-15"), ("31/12/2026", "2026-12-31"),
     ("Lundi 10 Décembre 2026", "2026-12-10")],
)  # fmt: skip
def test_formats_de_date_limite(liggeybi: Liggeybi, limite: str, attendue: str) -> None:
    fiche = liggeybi.fiche(champs(limite=limite))
    assert fiche is not None and fiche["limite"] == attendue and "anomalies" not in fiche


@pytest.mark.parametrize("limite", ["bientôt", "31 février 2027", "10 brumaire 2026", "le 10/12"])
def test_date_limite_illisible_est_notee(liggeybi: Liggeybi, limite: str) -> None:
    # Une date écrite mais illisible ne devient pas « non précisée » : le contrôle écartera l'offre.
    fiche = liggeybi.fiche(champs(limite=limite))
    assert fiche is not None and fiche["limite"] is None
    assert fiche["anomalies"] == ["date limite illisible"]


@pytest.mark.parametrize("sans_date", [lambda h: re.sub(r"<li><strong>Date limite.*?</li>", "", h), lambda h: h])
def test_sans_date_limite_ecrite_la_date_est_vide_sans_anomalie(
    liggeybi: Liggeybi, sans_date: Callable[[str], str]
) -> None:
    fiche = liggeybi.fiche(sans_date(champs(limite="")))
    assert fiche is not None and fiche["limite"] is None and "anomalies" not in fiche


@pytest.mark.parametrize(
    ("lieu", "ville"),
    [("Sacré-Cœur 3, Dakar", "Dakar"), ("Kahone, Kaolack, Sénégal", "Kaolack"), ("Thiès, Sénégal", "Thiès"),
     ("Village inconnu", "Village inconnu"), ("", "")],
)  # fmt: skip
def test_la_ville_est_celle_que_l_on_connait_dans_le_lieu(liggeybi: Liggeybi, lieu: str, ville: str) -> None:
    fiche = liggeybi.fiche(champs(lieu=lieu))
    assert fiche is not None and fiche["ville"] == ville


def test_entreprise_vide_dans_le_json_ld(liggeybi: Liggeybi) -> None:
    for organisation in ('{"name": null}', "null", '"UNOPS"'):
        h = re.sub(
            r'"hiringOrganization": \{[^}]*\}', f'"hiringOrganization": {organisation}', page("fiche_jsonld.html")
        )
        fiche = liggeybi.fiche(h)
        assert fiche is not None and fiche["entreprise"] == ""


@pytest.mark.parametrize(
    "h",
    [
        "<p>page changée</p>",
        '<div id="seo-shell"><h1>Comptable</h1></div>',  # pas de description
        '<div id="seo-shell"><article><p>Bac+3</p></article></div>',  # pas de titre
        '<script type="application/ld+json">{"@type": "JobPosting"</script>',  # JSON cassé, rien dans la page
    ],
)
def test_page_qui_a_change_donne_none(liggeybi: Liggeybi, h: str) -> None:
    assert liggeybi.fiche(h) is None

"""F22 : chaque lancement de la chaîne laisse un passage, avec les vrais chiffres du CSV."""

import csv
import logging
from collections import Counter
from datetime import date
from pathlib import Path

import pytest

from jobbip import collecte, pipeline
from jobbip.domaine.passages import BilanSite, Passage
from jobbip.domaine.ports import DepotIndisponible

JOUR = date(2026, 12, 10)


def annonce(n: int, **champs: str | None) -> dict[str, str | None]:
    base = {
        "site": "Bon",
        "titre": "Chauffeur",
        "entreprise": f"Exemple {n}",
        "ville": "Dakar",
        "limite": "2026-12-23",
        "type": "CDD",
        "lien": f"https://exemple.sn/{n}",
        "texte": "Date limite : 23 décembre 2026",
        "lue_le": "2026-12-10",
    }
    return {**base, **champs}


ANNONCES = [
    annonce(1),
    annonce(2),
    annonce(3, lien="https://exemple.sn/3-bis", entreprise="Exemple 1"),  # doublon de la 1
    annonce(4, limite="2026-12-05", texte="Date limite : 5 décembre 2026"),  # expirée
    annonce(5, entreprise=""),  # champ manquant
    annonce(6, entreprise="Particulier"),  # entreprise sans vrai nom
    annonce(7, texte="Date limite : 23 décembre 2026. Frais de dossier : 10 000 F à verser."),
    annonce(8, site="En pause"),  # site mis de côté : ni lu ni écarté
]


class FauxPassages:
    def __init__(self, en_panne: bool = False) -> None:
        self.en_panne = en_panne
        self.recus: list[Passage] = []

    def enregistrer(self, passage: Passage) -> None:
        if self.en_panne:
            raise DepotIndisponible("connexion refusée")
        self.recus.append(passage)

    def dernier(self) -> Passage | None:
        return self.recus[-1] if self.recus else None


@pytest.fixture
def fichier(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    fichier = tmp_path / "offres.json"
    collecte.enregistrer(ANNONCES, fichier)
    monkeypatch.setattr(collecte, "SITES", {"Bon": (), "Vide": ()})
    return fichier


def relever(fichier: Path) -> pipeline.Releve:
    """Le CSV est écrit par `executer`, puis ses chiffres sont relevés, comme dans `main`."""
    pannes = pipeline.executer(0, JOUR, fichier)
    return pipeline.relever(JOUR, pipeline.compter(fichier), pannes, fichier)


def lignes_du_csv(fichier: Path) -> list[dict[str, str]]:
    with fichier.with_suffix(".csv").open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=";"))


def test_les_chiffres_sont_ceux_du_csv_du_meme_lancement(fichier: Path) -> None:
    releve = relever(fichier)
    csv_ = Counter((x["site"], x["statut"]) for x in lignes_du_csv(fichier))
    lues = Counter(a["site"] for a in collecte.charger(fichier))
    bon = next(s for s in releve.sites if s.site == "Bon")
    assert bon == BilanSite(
        site="Bon",
        lues=lues["Bon"],
        nouvelles=0,
        pretes=csv_["Bon", "prête"],
        doublons=csv_["Bon", "doublon"],
        expirees=csv_["Bon", "expirée"],
        ecartees=lues["Bon"] - sum(n for (site, _), n in csv_.items() if site == "Bon"),
        en_panne=False,
    )
    assert (bon.pretes, bon.doublons, bon.expirees, bon.ecartees) == (2, 1, 1, 3)


def test_chaque_site_actif_a_son_bilan_et_les_sites_mis_de_cote_n_en_ont_pas(fichier: Path) -> None:
    releve = relever(fichier)
    assert [s.site for s in releve.sites] == ["Bon", "Vide"]
    assert releve.sites[1] == BilanSite("Vide", 0, 0, 0, 0, 0, 0, False)


def test_ecartees_par_raison_une_seule_fois_chacune(fichier: Path) -> None:
    releve = relever(fichier)
    assert dict(releve.raisons) == {
        "champ manquant : entreprise": 1,
        "entreprise sans vrai nom": 1,
        "demande d'argent": 1,
    }
    assert sum(n for _, n in releve.raisons) == sum(s.ecartees for s in releve.sites)


def test_nouvelles_annonces_et_sites_en_panne(fichier: Path) -> None:
    avant = pipeline.compter(fichier) - Counter({"Bon": 2})  # deux annonces de Bon lues pendant ce passage
    pipeline.executer(0, JOUR, fichier)
    releve = pipeline.relever(JOUR, avant, ["Vide"], fichier)
    assert releve.pannes == ["Vide"]
    assert [(s.site, s.nouvelles, s.en_panne) for s in releve.sites] == [("Bon", 2, False), ("Vide", 0, True)]


@pytest.mark.parametrize(
    ("motif", "public"),
    [
        ("demande d'argent", "demande d'argent"),
        ("champ manquant : entreprise", "champ manquant : entreprise"),
        ("date limite illisible", "date limite illisible"),
        ("critère interdit (physique)", "critère interdit (physique)"),
        ("contrat contradictoire", "contrat contradictoire"),
        ("contrats différents : « Stage » dans la liste, « CDD » dans la fiche", "contrat contradictoire"),
        ("champ manquant : téléphone de Awa", "autre raison"),
        ("Écrivez à awa@exemple.sn", "autre raison"),
    ],
)
def test_seules_les_raisons_connues_sortent(motif: str, public: str) -> None:
    assert pipeline.raison_publique(motif) == public


def test_la_commande_note_le_passage(monkeypatch: pytest.MonkeyPatch) -> None:
    bilan = BilanSite("Bon", 4, 1, 2, 0, 0, 2, False)
    releve = pipeline.Releve([], (bilan,), (("demande d'argent", 2),))
    monkeypatch.setattr(pipeline, "compter", lambda *_: Counter())
    monkeypatch.setattr(pipeline, "executer", lambda *_, **__: [])
    monkeypatch.setattr(pipeline, "relever", lambda *_, **__: releve)
    depot = FauxPassages()
    assert pipeline.main([], ouvrir_passages=lambda: depot) == 0
    [passage] = depot.recus
    assert passage.debut <= passage.fin
    assert (passage.avec_collecte, passage.sites, passage.raisons) == (True, (bilan,), (("demande d'argent", 2),))


def test_un_passage_sans_collecte_est_note_comme_tel(monkeypatch: pytest.MonkeyPatch) -> None:
    recus: list[int] = []

    def faux(maximum: int, aujourd_hui: date, lexique: object) -> list[str]:
        recus.append(maximum)
        return []

    monkeypatch.setattr(pipeline, "compter", lambda *_: Counter())
    monkeypatch.setattr(pipeline, "executer", faux)
    monkeypatch.setattr(pipeline, "relever", lambda *_, **__: pipeline.Releve([]))
    depot = FauxPassages()
    assert pipeline.main(["--sans-collecte"], ouvrir_passages=lambda: depot) == 0
    assert recus == [0]
    assert depot.recus[0].avec_collecte is False


def test_une_base_en_panne_ne_bloque_rien_mais_est_signalee(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(pipeline, "compter", lambda *_: Counter())
    monkeypatch.setattr(pipeline, "executer", lambda *_, **__: [])
    monkeypatch.setattr(pipeline, "relever", lambda *_, **__: pipeline.Releve([]))
    caplog.set_level(logging.ERROR)
    assert pipeline.main(["--sans-collecte"], ouvrir_passages=lambda: FauxPassages(en_panne=True)) == 1
    assert "Passage" in caplog.text and "connexion refusée" in caplog.text

    def sans_base() -> FauxPassages:
        raise DepotIndisponible("DATABASE_URL : absente")

    assert pipeline.main(["--sans-collecte"], ouvrir_passages=sans_base) == 1


def test_sans_depot_de_passages_rien_n_est_releve(monkeypatch: pytest.MonkeyPatch) -> None:
    """Les autres commandes et les tests de la chaîne ne relisent pas le JSON pour rien."""

    def interdit(*_: object, **__: object) -> None:
        raise AssertionError("relevé inattendu")

    monkeypatch.setattr(pipeline, "compter", interdit)
    monkeypatch.setattr(pipeline, "relever", interdit)
    monkeypatch.setattr(pipeline, "executer", lambda *_, **__: [])
    assert pipeline.main(["--sans-collecte"]) == 0

"""La chaîne complète : sites, JSON, contrôle, CSV."""

import csv
import logging
from datetime import date
from pathlib import Path

import pytest

from jobbip import collecte, pipeline
from jobbip.collecte.http import AccesRefuse, PageIndisponible, SourceIndisponible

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


def preparer(monkeypatch: pytest.MonkeyPatch, dossier: Path, annonces: list[dict[str, str | None]]) -> Path:
    fichier = dossier / "offres.json"
    collecte.enregistrer(annonces, fichier)
    monkeypatch.setattr(collecte, "SITES", {"Panne": (), "Bon": ()})
    return fichier


def lire(fichier: Path) -> list[dict[str, str]]:
    with fichier.with_suffix(".csv").open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=";"))


def test_seules_les_offres_vraies_et_completes_arrivent_dans_le_csv(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fichier = preparer(
        monkeypatch,
        tmp_path,
        [
            annonce(1),
            annonce(2, entreprise=""),
            annonce(3, texte="Date limite : 15 décembre 2026"),
            annonce(4, site="En pause"),
            annonce(5, entreprise="Particulier"),
        ],
    )
    avant = fichier.read_bytes()
    pipeline.executer(0, JOUR, fichier)
    assert [x["lien"][-1] for x in lire(fichier)] == ["1"]
    assert fichier.read_bytes() == avant  # rien n'est perdu ni corrigé dans le JSON


def test_une_offre_ecartee_ne_fait_pas_passer_la_bonne_pour_un_doublon(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fichier = preparer(
        monkeypatch,
        tmp_path,
        [
            annonce(1, ville="Dakar", texte="Date limite : 15 décembre 2026", entreprise="Exemple"),
            annonce(2, entreprise="Exemple"),
        ],
    )
    pipeline.executer(0, JOUR, fichier)
    assert [(x["lien"][-1], x["statut"]) for x in lire(fichier)] == [("2", "prête")]


def test_sans_date_dans_l_annonce_la_date_du_site_n_est_jamais_montree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fichier = preparer(
        monkeypatch,
        tmp_path,
        [annonce(1, texte="", limite="2026-12-11"), annonce(2), annonce(3, texte="", limite="2026-12-09")],
    )
    pipeline.executer(0, JOUR, fichier)
    assert [(x["lien"][-1], x["statut"], x["date_limite"]) for x in lire(fichier)] == [
        ("2", "prête", "2026-12-23"),
        ("1", "prête", "non précisée"),
        ("3", "expirée", "non précisée"),  # le site a retiré l'annonce
    ]


def test_entre_deux_doublons_on_garde_celui_qui_donne_la_date(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fichier = preparer(
        monkeypatch, tmp_path, [annonce(1, texte="", entreprise="Exemple"), annonce(2, entreprise="Exemple")]
    )
    pipeline.executer(0, JOUR, fichier)
    assert [(x["lien"][-1], x["statut"]) for x in lire(fichier)] == [("2", "prête"), ("1", "doublon")]


def test_un_site_en_panne_n_arrete_pas_les_autres_et_relancer_ne_change_rien(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    fichier = preparer(monkeypatch, tmp_path, [])

    def faux_collecter(
        maximum: int, fichier: Path, seulement: str, injoignables: list[str]
    ) -> list[dict[str, str | None]]:
        if seulement == "Panne":
            raise KeyError("page changée")
        connues = collecte.charger(fichier)
        if not connues:
            collecte.enregistrer([annonce(1)], fichier)
        return collecte.charger(fichier)

    monkeypatch.setattr(collecte, "collecter", faux_collecter)
    with caplog.at_level(logging.INFO):
        assert pipeline.executer(5, JOUR, fichier) == ["Panne"]
    premier = fichier.with_suffix(".csv").read_bytes()
    assert "Bon : 1 lues, 1 nouvelles, 1 prêtes, 0 doublons, 0 expirées, 0 écartées" in caplog.text
    pipeline.executer(5, JOUR, fichier)
    assert fichier.with_suffix(".csv").read_bytes() == premier


@pytest.mark.parametrize("erreur", [AccesRefuse("403"), SourceIndisponible("x"), PageIndisponible("404")])
def test_un_refus_ou_un_site_injoignable_est_signale(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, erreur: Exception
) -> None:
    class SiteFerme:
        def __init__(self, racine: str) -> None: ...

        def page(self, url: str) -> str:
            raise erreur

    fichier = preparer(monkeypatch, tmp_path, [])
    monkeypatch.setattr(collecte, "Site", SiteFerme)
    monkeypatch.setattr(collecte, "SITES", {"Bon": ("x", ["/l"], None, None)})
    assert pipeline.executer(5, JOUR, fichier) == ["Bon"]


def test_le_journal_dit_pourquoi_une_offre_est_ecartee(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    fichier = preparer(monkeypatch, tmp_path, [annonce(1, entreprise="", texte="Date limite : 15 décembre 2026")])
    with caplog.at_level(logging.INFO):
        pipeline.executer(0, JOUR, fichier)
    assert "date limite contradictoire" in caplog.text and "champ manquant : entreprise" in caplog.text


def test_un_csv_interrompu_garde_l_ancien(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fichier = preparer(monkeypatch, tmp_path, [annonce(1)])
    pipeline.executer(0, JOUR, fichier)
    avant = fichier.with_suffix(".csv").read_bytes()

    def coupure(*_: object) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr("os.replace", coupure)
    with pytest.raises(KeyboardInterrupt):
        pipeline.executer(0, date(2027, 1, 1), fichier)
    assert fichier.with_suffix(".csv").read_bytes() == avant


def test_seuls_les_sites_fiables_sont_actifs() -> None:
    """Expat-Dakar : réactivé par Idy le 11/12/2026, le contrôle écarte ses annonces douteuses."""
    assert set(collecte.SITES) == {"Liggeybi", "Expat-Dakar"}
    assert "Senjob" in collecte.EN_PAUSE


@pytest.mark.parametrize(("pannes", "code"), [([], 0), (["Liggeybi"], 1)])
def test_la_commande_signale_une_panne(monkeypatch: pytest.MonkeyPatch, pannes: list[str], code: int) -> None:
    recus: list[int] = []

    def faux(maximum: int, aujourd_hui: date, lexique: object) -> list[str]:
        recus.append(maximum)
        return pannes

    monkeypatch.setattr(pipeline, "executer", faux)
    assert pipeline.main(["--sans-collecte"]) == code
    assert recus == [0]


def test_une_anomalie_vue_a_la_collecte_ecarte_l_annonce() -> None:
    bonne = annonce(1)
    assert "date limite illisible" not in pipeline.raisons(bonne, date(2026, 12, 10))
    avec = {**bonne, "anomalies": ["date limite illisible"]}
    assert "date limite illisible" in pipeline.raisons(avec, date(2026, 12, 10))

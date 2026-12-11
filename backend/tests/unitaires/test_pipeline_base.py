"""Dernière étape de la chaîne : les offres prêtes vont en base."""

import logging
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import cast

import pytest
from pydantic import SecretStr

from jobbip import collecte, pipeline
from jobbip.bipeur.service import BilanBips, Bipeur
from jobbip.domaine.offres import Bilan, OffreVerifiee
from jobbip.domaine.ports import DepotIndisponible
from jobbip.persistance.db import creer_moteur
from jobbip.persistance.depots import DepotOffresSQL
from tests.faux_comptes import FauxDepot as FauxDepotComptes

JOUR = date(2026, 12, 10)


class FauxDepot:
    def __init__(self) -> None:
        self.recues: list[list[OffreVerifiee]] = []

    def synchroniser(self, offres: Sequence[OffreVerifiee]) -> Bilan:
        self.recues.append(list(offres))
        return Bilan(len(offres), 0, 0)


def annonce(n: int, **champs: str | None) -> dict[str, str | None]:
    base = {
        "site": "Bon",
        "titre": "Chauffeur",
        "entreprise": f"Exemple {n}",
        "ville": "thies",
        "limite": "2026-12-23",
        "type": "CDD",
        "lien": f"https://exemple.sn/{n}",
        "texte": "Date limite : 23 décembre 2026\nBac+2 minimum\n3 ans d'expérience",
        "lue_le": "2026-12-09",
    }
    return {**base, **champs}


@pytest.fixture
def fichier(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(collecte, "SITES", {"Bon": ()})
    return tmp_path / "offres.json"


def test_seules_les_offres_pretes_vont_en_base(fichier: Path) -> None:
    annonces = [
        annonce(1),
        annonce(2, texte=""),
        annonce(3, entreprise=""),  # incomplète
        annonce(4, entreprise="Exemple 1"),  # doublon
        annonce(5, limite="2026-12-01", texte=""),  # expirée
        annonce(6, site="En pause"),
    ]
    collecte.enregistrer(annonces, fichier)
    depot = FauxDepot()
    assert pipeline.mettre_en_base(JOUR, lambda: depot, fichier)
    ((datee, sans_date),) = depot.recues
    assert datee == OffreVerifiee(
        lien="https://exemple.sn/1",
        source="Bon",
        titre="Chauffeur",
        entreprise="Exemple 1",
        ville="Thiès",
        contrat="cdd",
        metiers=("transport",),
        annees=3,
        diplome=2,
        date_limite=date(2026, 12, 23),
        retrait_prevu_le=date(2026, 12, 23),
        texte=str(annonces[0]["texte"]),
        cle_doublon=datee.cle_doublon,
        vue_le=date(2026, 12, 9),
    )
    assert datee.cle_doublon.endswith("|exemple 1|thies")
    # la date ajoutée par le site n'est jamais présentée comme la date limite
    assert (sans_date.date_limite, sans_date.retrait_prevu_le) == (None, date(2026, 12, 23))


def test_sans_aucune_annonce_la_base_n_est_pas_videe(fichier: Path) -> None:
    depot = FauxDepot()
    assert not pipeline.mettre_en_base(JOUR, lambda: depot, fichier)
    assert depot.recues == []


def test_une_base_en_panne_est_signalee_sans_mot_de_passe(fichier: Path, caplog: pytest.LogCaptureFixture) -> None:
    collecte.enregistrer([annonce(1)], fichier)
    url = SecretStr("postgresql://jobbip:motdepasse-fictif@127.0.0.1:1/absente")
    with caplog.at_level(logging.INFO):
        assert not pipeline.mettre_en_base(JOUR, lambda: DepotOffresSQL(creer_moteur(url)), fichier)
    assert "Base" in caplog.text
    assert "motdepasse-fictif" not in caplog.text


@pytest.mark.parametrize(("en_base", "code"), [(True, 0), (False, 1)])
def test_la_commande_fait_le_csv_puis_la_base(monkeypatch: pytest.MonkeyPatch, en_base: bool, code: int) -> None:
    etapes: list[str] = []

    def faux_executer(maximum: int, aujourd_hui: date, lexique: object) -> list[str]:
        etapes.append("csv")
        return []

    def faux_base(aujourd_hui: date, ouvrir: object, lexique: object) -> bool:
        etapes.append("base")
        return en_base

    monkeypatch.setattr(pipeline, "executer", faux_executer)
    monkeypatch.setattr(pipeline, "mettre_en_base", faux_base)
    assert pipeline.main(["--sans-collecte"], ouvrir=FauxDepot) == code
    assert etapes == ["csv", "base"]


def test_configuration_absente_signalee(fichier: Path, caplog: pytest.LogCaptureFixture) -> None:
    collecte.enregistrer([annonce(1)], fichier)

    def ouvrir() -> FauxDepot:
        raise DepotIndisponible("DATABASE_URL : absente")

    assert not pipeline.mettre_en_base(JOUR, ouvrir, fichier)
    assert "DATABASE_URL" in caplog.text


class FauxBipeur:
    def __init__(self, echecs: int = 0) -> None:
        self.echecs, self.passages = echecs, 0

    def biper(self) -> BilanBips:
        self.passages += 1
        return BilanBips(1, 0, self.echecs)


@pytest.mark.parametrize(
    ("options", "en_base", "echecs", "passages", "code"),
    [([], True, 0, 1, 0), ([], True, 2, 1, 1), ([], False, 0, 0, 1), (["--sans-bips"], True, 0, 0, 0)],
)
def test_les_bips_partent_apres_la_mise_en_base(
    monkeypatch: pytest.MonkeyPatch, options: list[str], en_base: bool, echecs: int, passages: int, code: int
) -> None:
    monkeypatch.setattr(pipeline, "executer", lambda *_, **__: [])
    monkeypatch.setattr(pipeline, "mettre_en_base", lambda *_, **__: en_base)
    bipeur = FauxBipeur(echecs)
    resultat = pipeline.main(
        ["--sans-collecte", *options], ouvrir=FauxDepot, ouvrir_les_bips=lambda: cast(Bipeur, bipeur)
    )
    assert (resultat, bipeur.passages) == (code, passages)


def test_base_en_panne_pendant_les_bips(caplog: pytest.LogCaptureFixture) -> None:
    def ouvrir() -> Bipeur:
        raise DepotIndisponible("DATABASE_URL : absente")

    assert pipeline.biper(ouvrir) is False
    assert "DATABASE_URL" in caplog.text


def test_le_menage_est_fait_meme_sans_bips(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pipeline, "executer", lambda *_, **__: [])
    comptes = FauxDepotComptes()
    assert pipeline.main(["--sans-collecte"], ouvrir_les_comptes=lambda: comptes) == 0
    assert len(comptes.purges) == 1

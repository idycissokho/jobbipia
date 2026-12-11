"""Dernière étape de la chaîne : les offres prêtes vont en base."""

import logging
from collections.abc import Sequence
from datetime import date
from pathlib import Path

import pytest
from pydantic import SecretStr

from jobbip import collecte, pipeline
from jobbip.domaine.offres import Bilan, OffreVerifiee
from jobbip.domaine.ports import DepotIndisponible
from jobbip.persistance.db import creer_moteur
from jobbip.persistance.depots import DepotOffresSQL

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

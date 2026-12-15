"""Toutes les sources d'offres, actives ou en pause, respectent le même contrat `SourceOffres`."""

from urllib.parse import urlsplit

import pytest

from jobbip.collecte import EN_PAUSE, SITES
from jobbip.domaine.ports import SourceOffres

SOURCES = {**SITES, **EN_PAUSE}


def test_liggeybi_et_expat_dakar_sont_actifs_senjob_en_pause() -> None:
    assert list(SITES) == ["Liggeybi", "Expat-Dakar"]
    assert list(EN_PAUSE) == ["Senjob"]


@pytest.mark.parametrize("nom", SOURCES)
def test_implemente_source_offres(nom: str) -> None:
    source = SOURCES[nom]
    assert isinstance(source, SourceOffres)
    assert source.nom == nom


@pytest.mark.parametrize("nom", SOURCES)
def test_racine_https_et_pages_relatives_bornees(nom: str) -> None:
    source = SOURCES[nom]
    assert urlsplit(source.racine).scheme == "https" and not source.racine.endswith("/")
    assert 0 < len(source.pages) <= 10  # plafond : jamais tout le site
    assert all(p.startswith("/") and not p.startswith("//") for p in source.pages)


@pytest.mark.parametrize("nom", SOURCES)
def test_une_page_vide_ne_donne_ni_annonce_ni_fiche(nom: str) -> None:
    source = SOURCES[nom]
    assert source.liste(source.pages[0], "<html><body></body></html>") == []
    assert source.fiche("<html><body><p>page changée</p></body></html>") is None


@pytest.mark.parametrize("nom", SOURCES)
def test_les_liens_restent_sur_le_site(nom: str) -> None:
    source = SOURCES[nom]
    hote = urlsplit(source.racine).hostname
    h = '<a href="https://ailleurs.sn/offre/x">x</a><a href="javascript:alert(1)">y</a>'
    assert all(urlsplit(a["lien"]).hostname == hote for a in source.liste(source.pages[0], h))

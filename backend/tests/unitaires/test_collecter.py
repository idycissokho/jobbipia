"""La collecte continue quand une page ou un site tombe."""

import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from jobbip import collecte
from jobbip.collecte.http import AccesRefuse, PageIndisponible, SourceIndisponible
from jobbip.domaine.annonces import Annonce, Fiche


class FausseSource:
    """Une source dont la liste et la fiche sont données par le test."""

    def __init__(
        self,
        nom: str,
        pages: tuple[str, ...],
        liste: Callable[[str], list[Annonce]],
        fiche: Callable[[str], Fiche | None],
    ) -> None:
        self.nom, self.racine, self.pages = nom, nom, pages
        self._liste, self._fiche = liste, fiche

    def liste(self, chemin: str, html: str) -> list[Annonce]:
        return self._liste(html)

    def fiche(self, html: str) -> Fiche | None:
        return self._fiche(html)


def lancer(
    dossier: Path,
    monkeypatch: pytest.MonkeyPatch,
    erreurs: dict[str, Exception],
    listes: tuple[str, ...] = ("/l",),
    illisibles: tuple[str, ...] = (),
) -> tuple[list[str], list[str]]:
    demandees: list[str] = []

    class FauxSite:
        def __init__(self, racine: str) -> None: ...

        def page(self, url: str) -> str:
            demandees.append(url)
            if url in erreurs:
                raise erreurs[url]
            return url

    def liste(page: str) -> list[Annonce]:
        return [{"site": "x", "titre": "Chauffeur", "ville": "", "lien": f"{page}/{i}"} for i in range(4)]

    def fiche(page: str) -> Fiche | None:
        if page in illisibles:
            raise KeyError("title")
        return {"entreprise": "", "limite": None, "type": None, "texte": "texte"}

    monkeypatch.setattr(collecte, "Site", FauxSite)
    monkeypatch.setattr(collecte, "SITES", {n: FausseSource(n, listes, liste, fiche) for n in ("x", "y")})
    offres = collecte.collecter(len(listes) * 4, dossier / "d" / "offres.json")
    return [o["lien"] for o in offres], demandees


def test_une_fiche_en_panne_est_sautee(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    liens, _ = lancer(tmp_path, monkeypatch, {"x/l/0": PageIndisponible("404"), "x/l/2": SourceIndisponible("500")})
    assert liens == ["x/l/1", "x/l/3", "y/l/0", "y/l/1", "y/l/2", "y/l/3"]


def test_deux_pannes_de_suite_arretent_le_site_mais_pas_les_autres(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    panne = SourceIndisponible("500")
    liens, demandees = lancer(tmp_path, monkeypatch, {"x/l/1": panne, "x/l/2": panne})
    assert "x/l/3" not in demandees
    assert liens == ["x/l/0", "y/l/0", "y/l/1", "y/l/2", "y/l/3"]


@pytest.mark.parametrize("erreur", [AccesRefuse("403"), SourceIndisponible("x"), PageIndisponible("404")])
def test_un_site_inaccessible_n_empeche_pas_les_autres(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, erreur: Exception
) -> None:
    liens, demandees = lancer(tmp_path, monkeypatch, {"x/l": erreur})
    assert [d for d in demandees if d.startswith("x")] == ["x/l"]
    assert len(liens) == 4


def test_le_fichier_des_annonces_reste_dans_backend_donnees() -> None:
    assert collecte.FICHIER.relative_to(Path(__file__).parents[2]).as_posix() == "donnees/offres.json"


def test_une_page_absente_entre_deux_pannes_prouve_que_le_site_repond(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    panne = SourceIndisponible("500")
    erreurs = {"x/l/0": panne, "x/l/1": PageIndisponible("404", 404), "x/l/2": panne}
    liens, _ = lancer(tmp_path, monkeypatch, erreurs)
    assert "x/l/3" in liens


def test_une_fiche_mal_formee_n_arrete_pas_la_collecte(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    liens, _ = lancer(tmp_path, monkeypatch, {}, illisibles=("x/l/1",))
    assert len(liens) == 7 and "x/l/1" not in liens


def test_une_page_de_liste_absente_ne_perd_pas_les_annonces_trouvees(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    liens, _ = lancer(tmp_path, monkeypatch, {"x/m": PageIndisponible("404", 404)}, listes=("/l", "/m"))
    assert [x for x in liens if x.startswith("x")] == ["x/l/0", "x/l/1", "x/l/2", "x/l/3"]


def test_une_ecriture_interrompue_ne_detruit_pas_le_fichier(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fichier = tmp_path / "offres.json"
    collecte.enregistrer([{"lien": "a"}], fichier)

    def coupure(*_: object) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr("os.replace", coupure)
    with pytest.raises(KeyboardInterrupt):
        collecte.enregistrer([{"lien": "b"}], fichier)
    assert collecte.charger(fichier) == [{"lien": "a"}]


def test_une_fiche_mal_formee_est_notee_dans_le_journal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="jobbip"):
        lancer(tmp_path, monkeypatch, {}, illisibles=("x/l/1",))
    assert "fiche mal formée : x/l/1" in caplog.text
    assert "x : 3 nouvelle(s) annonce(s)" in caplog.text


def collecter_une(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, liste_type: str | None, fiche_type: str | None
) -> list[dict[str, Any]]:
    class FauxSite:
        def __init__(self, racine: str) -> None: ...

        def page(self, url: str) -> str:
            return url

    def liste(page: str) -> list[Annonce]:
        annonce: Annonce = {"site": "x", "lien": f"{page}/0"}
        if liste_type:
            annonce["type"] = liste_type
        return [annonce]

    def fiche(page: str) -> Fiche | None:
        return {"titre": "Comptable", "type": fiche_type, "texte": "texte"}

    monkeypatch.setattr(collecte, "Site", FauxSite)
    monkeypatch.setattr(collecte, "SITES", {"x": FausseSource("x", ("/stage",), liste, fiche)})
    return collecte.collecter(5, tmp_path / "offres.json")


@pytest.mark.parametrize(
    ("liste_type", "fiche_type", "attendu"),
    [
        ("Stage", None, "Stage"),  # la page de stage dit le contrat quand la fiche ne le dit pas
        ("Stage", "Stage de fin d'études", "Stage de fin d'études"),  # même contrat : la fiche, plus précise
        (None, "CDD", "CDD"),
        ("Stage", "Temps plein", "Temps plein"),  # un contrat que l'on ne reconnaît pas n'est pas une contradiction
    ],
)
def test_le_contrat_vient_de_la_fiche_sinon_de_la_liste(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, liste_type: str | None, fiche_type: str | None, attendu: str
) -> None:
    [offre] = collecter_une(tmp_path, monkeypatch, liste_type, fiche_type)
    assert offre["type"] == attendu and "anomalies" not in offre


def test_une_offre_de_stage_dont_la_fiche_dit_cdd_est_gardee_avec_son_anomalie(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Gardée dans le JSON pour ne pas être relue chaque jour ; le contrôle l'écarte du CSV.
    [offre] = collecter_une(tmp_path, monkeypatch, "Stage", "CDD")
    assert offre["type"] == "CDD"
    assert offre["anomalies"] == ["contrats différents : « Stage » dans la liste, « CDD » dans la fiche"]
    assert collecte.collecter(5, tmp_path / "offres.json") == [offre]  # pas redemandée

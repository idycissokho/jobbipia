"""La collecte continue quand une page ou un site tombe."""

from pathlib import Path

import pytest

from jobbip import collecte
from jobbip.collecte.http import AccesRefuse, PageIndisponible, SourceIndisponible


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

    def liste(page: str) -> list[dict[str, str]]:
        return [{"site": "x", "titre": "Chauffeur", "ville": "", "lien": f"{page}/{i}"} for i in range(4)]

    def fiche(page: str) -> dict[str, str | None]:
        if page in illisibles:
            raise KeyError("title")
        return {"entreprise": "", "limite": None, "type": None, "texte": "texte"}

    monkeypatch.setattr(collecte, "Site", FauxSite)
    monkeypatch.setattr(collecte, "SITES", {n: (n, list(listes), liste, fiche) for n in ("x", "y")})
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

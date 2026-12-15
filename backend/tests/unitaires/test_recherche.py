"""Les offres d'une personne : triées, filtrées, page par page."""

from dataclasses import replace

from jobbip.domaine.comptes import Compte
from jobbip.recherche import Recherche
from tests.faux_comptes import FausseVitrine, FauxProfils, Horloge
from tests.unitaires.test_comparaison import AWA, OFFRE

PARFAITE = OFFRE
SANS_EXPERIENCE = replace(OFFRE, id=2, annees=None, contrat="cdd")
TROP_LOIN = replace(OFFRE, id=3, annees=9)
AUTRE_VILLE = replace(OFFRE, id=4, ville="Thiès")
SANS_DATE = replace(OFFRE, id=5, date_limite=None)


def recherche() -> Recherche:
    offres = [TROP_LOIN, SANS_DATE, SANS_EXPERIENCE, AUTRE_VILLE, PARFAITE]
    return Recherche(FauxProfils({1: Compte("awa@exemple.sn", AWA)}), FausseVitrine(offres), Horloge())


def ids(r: Recherche, **filtres: object) -> tuple[int, list[int]]:
    page = r.offres(1, **filtres)  # type: ignore[arg-type]
    return page.total, [x.offre.id for x in page.offres]


def test_les_meilleures_d_abord_puis_la_date_la_plus_proche() -> None:
    assert ids(recherche()) == (4, [1, 5, 2, 3])


def test_filtres() -> None:
    assert ids(recherche(), contrat="cdd") == (1, [2])
    assert ids(recherche(), score_min=70) == (3, [1, 5, 2])


def test_page_par_page() -> None:
    assert ids(recherche(), nombre=2) == (4, [1, 5])
    assert ids(recherche(), nombre=2, debut=2) == (4, [2, 3])
    assert ids(recherche(), debut=10) == (4, [])


def test_une_offre_hors_criteres_reste_lisible_sans_score() -> None:
    """Le lien d'un ancien bip marche encore après un changement de profil."""
    trouvee = recherche().offre(1, 4)
    assert trouvee is not None and trouvee.comparaison is None
    parfaite = recherche().offre(1, 1)
    assert parfaite is not None and parfaite.comparaison is not None
    assert recherche().offre(1, 99) is None


def test_un_compte_supprime_ne_voit_plus_rien() -> None:
    r = recherche()
    assert r.offres(2).total == 0
    assert r.offre(2, 1) is None


# F21 : la recherche sans compte, faite par Aïda avant toute inscription
VISITEUR = replace(AWA, prenom="", contrats=("cdi", "cdd", "stage", "freelance", "interim", "alternance"), diplome=None)
STAGE = replace(OFFRE, id=6, contrat="stage", annees=0)


def test_sans_compte_les_meilleures_d_abord_et_trois_au_plus() -> None:
    vitrine = FausseVitrine([TROP_LOIN, SANS_DATE, SANS_EXPERIENCE, AUTRE_VILLE, PARFAITE])
    page = Recherche(FauxProfils(), vitrine, Horloge()).sans_compte(VISITEUR)
    assert (page.total, [x.offre.id for x in page.offres]) == (4, [1, 5, 2])


def test_sans_compte_le_meme_calcul_qu_avec_un_compte() -> None:
    """Même personne, mêmes offres : mêmes scores et mêmes raisons que GET /offres."""
    offres = [TROP_LOIN, SANS_DATE, SANS_EXPERIENCE, PARFAITE]
    r = Recherche(FauxProfils({1: Compte("awa@exemple.sn", VISITEUR)}), FausseVitrine(offres), Horloge())
    avec_compte = r.offres(1, nombre=3).offres
    assert r.sans_compte(VISITEUR).offres == avec_compte


def test_sans_compte_tous_les_contrats_sont_cherches() -> None:
    r = Recherche(FauxProfils(), FausseVitrine([STAGE]), Horloge())
    assert [x.offre.id for x in r.sans_compte(replace(VISITEUR, annees=0)).offres] == [6]


def test_sans_compte_rien_n_est_lu_ni_ecrit_dans_les_profils() -> None:
    profils = FauxProfils()
    Recherche(profils, FausseVitrine([PARFAITE]), Horloge()).sans_compte(VISITEUR)
    assert profils.comptes == {}

"""POST /recherche avec une vraie base : le même calcul que GET /offres, et aucune ligne écrite."""

from sqlalchemy import Engine, inspect, text

from tests.integration.test_profil_offres import Appli, offre

DEMANDE = {"metier": "comptabilite", "ville": "Dakar", "annees_experience": 3}


def photo(base: Engine) -> dict[str, int]:
    """Le nombre de lignes de chaque table."""
    with base.connect() as c:
        tables = inspect(c).get_table_names()
        return {t: int(c.scalar(text(f'SELECT count(*) FROM "{t}"')) or 0) for t in tables}


def test_aucune_ligne_ecrite(base: Engine) -> None:
    appli = Appli(base)
    appli.publier(offre(1), offre(2, annees=None), offre(3, annees=9))
    avant = photo(base)
    assert len(avant) > 5
    reponse = appli.visiteur().post("/recherche", json=DEMANDE)
    assert reponse.status_code == 200
    assert reponse.json()["total"] == 3
    assert photo(base) == avant


def test_le_meme_calcul_que_get_offres(base: Engine) -> None:
    appli = Appli(base)
    appli.publier(
        offre(1),
        offre(2, annees=None),
        offre(3, annees=9),
        offre(4, diplome=None, contrat="cdd"),
        offre(5, contrat="stage", annees=0),  # exclu par défaut d'un compte de 3 ans d'expérience
    )
    # le même profil qu'Aïda, inscrit par /inscription : sans diplôme, contrats par défaut
    awa = appli.connecter(diplome=None)
    sans_compte = appli.visiteur().post("/recherche", json=DEMANDE).json()
    avec_compte = awa.get("/offres", params={"nombre": 3}).json()
    assert sans_compte == avec_compte


def test_ni_texte_complet_ni_date_du_site(base: Engine) -> None:
    appli = Appli(base)
    appli.publier(offre(1))
    reponse = appli.visiteur().post("/recherche", json=DEMANDE)
    assert [o["id"] for o in reponse.json()["offres"]] != []
    assert "Texte complet" not in reponse.text
    assert "retrait" not in reponse.text

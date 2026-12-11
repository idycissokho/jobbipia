"""De l'inscription à la déconnexion, avec une vraie base."""

import re

from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from jobbip.api.dependances import Services
from jobbip.api.main import creer_application
from jobbip.bipeur.service import Bipeur
from jobbip.comptes import Comptes
from jobbip.config import Configuration
from jobbip.persistance.comptes import DepotComptesSQL
from jobbip.persistance.contacts import DepotContactsSQL, DepotEnvoisSQL
from jobbip.persistance.profils import DepotProfilsSQL
from jobbip.persistance.signalements import DepotSignalementsSQL
from jobbip.persistance.vitrine import VitrineSQL
from jobbip.recherche import Recherche
from tests.faux_comptes import FauxCourrier


def test_parcours_complet(base: Engine) -> None:
    site = "https://jobbip.example"
    config = Configuration(_env_file=None, database_url="postgresql://x@localhost/x", url_site=site)
    courrier = FauxCourrier()
    profils = DepotProfilsSQL(base)
    services = Services(
        Comptes(DepotComptesSQL(base), courrier, site),
        profils,
        Recherche(profils, VitrineSQL(base)),
        DepotContactsSQL(base),
        DepotSignalementsSQL(base),
        Bipeur(DepotEnvoisSQL(base), Recherche(profils, VitrineSQL(base)), {}),
    )
    client = TestClient(creer_application(config, services), base_url="https://api.jobbip.example")
    corps = {
        "prenom": "Awa",
        "metier": "comptabilite",
        "email": "awa@exemple.sn",
        "annees_experience": 3,
        "consentement": True,
    }
    assert client.post("/inscription", json=corps).status_code == 202
    trouve = re.search(r"jeton=([\w-]+)", courrier.envoyes[0].texte)
    assert trouve
    assert client.post("/connexion", json={"jeton": trouve[1]}).status_code == 204
    assert client.get("/connexion").status_code == 204
    with base.connect() as c:
        tout = str([*c.execute(text("SELECT * FROM liens_connexion")), *c.execute(text("SELECT * FROM sessions"))])
    assert trouve[1] not in tout
    assert client.cookies["__Host-session"] not in tout
    assert client.post("/deconnexion").status_code == 204
    assert client.get("/connexion").status_code == 401

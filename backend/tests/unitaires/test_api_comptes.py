"""Routes d'inscription et de connexion, sans base ni mail réels."""

import logging
import re
from typing import Any

import pytest
from fastapi.testclient import TestClient

from jobbip.api.dependances import Services
from jobbip.api.limites import LimiteDebit
from jobbip.api.main import creer_application
from jobbip.bipeur.service import Bipeur
from jobbip.comptes import Comptes
from jobbip.config import Configuration
from jobbip.domaine.ports import DepotIndisponible
from jobbip.recherche import Recherche
from tests.faux_comptes import (
    DEBUT,
    FausseVitrine,
    FauxContacts,
    FauxCourrier,
    FauxDepot,
    FauxEnvois,
    FauxProfils,
    FauxSignalements,
    Horloge,
)

SITE = "https://jobbip.example"
AWA: dict[str, Any] = {
    "prenom": "Awa",
    "metier": "comptabilite",
    "email": "Awa@Exemple.sn",
    "annees_experience": 10,
    "diplome": "bac+3",
    "ville": "Dakar",
    "consentement": True,
}


class Appli:
    def __init__(self, site: str = SITE, maximum: int = 100) -> None:
        self.depot, self.courrier, self.horloge = FauxDepot(), FauxCourrier(), Horloge()
        config = Configuration(_env_file=None, database_url="postgresql://x@localhost/x", url_site=site)
        comptes = Comptes(self.depot, self.courrier, site, self.horloge)
        limite = LimiteDebit(maximum, 600)
        self.client = TestClient(
            creer_application(
                config,
                Services(
                    comptes,
                    FauxProfils(),
                    Recherche(FauxProfils(), FausseVitrine()),
                    FauxContacts(),
                    FauxSignalements(),
                    Bipeur(FauxEnvois(), Recherche(FauxProfils(), FausseVitrine()), {}),
                ),
                limite,
            ),
            base_url="https://api.jobbip.example",
            raise_server_exceptions=False,
        )

    def dernier_jeton(self) -> str:
        trouve = re.search(r"jeton=([\w-]+)", self.courrier.envoyes[-1].texte)
        assert trouve
        return trouve[1]


@pytest.fixture
def appli() -> Appli:
    return Appli()


def test_s_inscrire_puis_se_connecter_puis_se_deconnecter(appli: Appli) -> None:
    c = appli.client
    assert c.post("/inscription", json=AWA).status_code == 202
    assert c.get("/connexion").status_code == 401
    reponse = c.post("/connexion", json={"jeton": appli.dernier_jeton()})
    assert (reponse.status_code, reponse.content) == (204, b"")
    cookie = reponse.headers["set-cookie"].lower()
    assert cookie.startswith("__host-session=")
    assert all(x in cookie for x in ("httponly", "secure", "samesite=lax", "path=/", "max-age=2592000"))
    assert "domain" not in cookie
    assert c.get("/connexion").status_code == 204
    ancien = dict(c.cookies)
    assert c.post("/deconnexion").status_code == 204
    assert not c.cookies
    c.cookies.update(ancien)  # un cookie copié avant ne marche plus
    assert c.get("/connexion").status_code == 401


def test_l_inscription_est_lue_telle_qu_elle_est_ecrite(appli: Appli) -> None:
    appli.client.post("/inscription", json=AWA)
    (compte,) = appli.depot.comptes.values()
    assert (compte.prenom, compte.email, compte.metiers) == ("Awa", "awa@exemple.sn", ("comptabilite",))
    assert (compte.ville, compte.partout, compte.annees, compte.diplome) == ("Dakar", False, 10, 3)
    assert compte.consentement_le == DEBUT


def test_ville_et_diplome_sont_facultatifs(appli: Appli) -> None:
    corps = {k: v for k, v in AWA.items() if k not in ("ville", "diplome")}
    assert appli.client.post("/inscription", json=corps).status_code == 202
    (compte,) = appli.depot.comptes.values()
    assert (compte.ville, compte.partout, compte.diplome) == (None, True, None)


@pytest.mark.parametrize("prenom", ["Awa", "Ndèye Fatou", "N’Diaye", "Marie-Thérèse"])
def test_prenoms_acceptes(appli: Appli, prenom: str) -> None:
    assert appli.client.post("/inscription", json={**AWA, "prenom": prenom}).status_code == 202


@pytest.mark.parametrize(
    ("champ", "valeur", "message"),
    [
        ("prenom", "  ", "Écris ton prénom."),
        ("prenom", "A" * 41, "Écris ton prénom."),
        ("prenom", "Gagne www.arnaque.example", "Écris ton prénom."),  # il est recopié dans un mail
        ("prenom", "Awa\nBcc", "Écris ton prénom."),
        ("metier", "astronaute", None),
        ("email", "awa@", "Écris une adresse complète, comme awa@exemple.sn."),
        ("email", "awa@exemple.sn\nBcc: x@y.sn", "Écris une adresse complète, comme awa@exemple.sn."),
        ("consentement", False, "Coche cette case pour continuer."),
        ("consentement", None, "Coche cette case pour continuer."),
        ("ville", "Paris", None),
        ("diplome", "licence", None),
        ("annees_experience", -1, None),
        ("annees_experience", 61, None),
        ("annees_experience", None, None),
        ("telephone", "123", "Écris un numéro à 9 chiffres, comme 77 000 00 00."),
        ("age", 30, None),  # rien de plus que le nécessaire
    ],
)
def test_champ_refuse(appli: Appli, champ: str, valeur: object, message: str | None) -> None:
    reponse = appli.client.post("/inscription", json={**AWA, champ: valeur})
    assert reponse.status_code == 422
    erreurs = reponse.json()["erreurs"]
    assert list(erreurs) == [champ]
    assert message is None or erreurs[champ] == message
    assert "arnaque" not in reponse.text  # la valeur reçue n'est pas renvoyée
    assert not appli.depot.comptes and not appli.courrier.envoyes


def test_sans_consentement_rien_n_est_enregistre(appli: Appli) -> None:
    corps = {k: v for k, v in AWA.items() if k != "consentement"}
    reponse = appli.client.post("/inscription", json=corps)
    assert reponse.json()["erreurs"] == {"consentement": "Coche cette case pour continuer."}
    assert not appli.depot.comptes


def test_la_reponse_ne_dit_pas_si_l_adresse_est_connue(appli: Appli) -> None:
    def reponse(chemin: str, corps: dict[str, Any]) -> tuple[int, bytes, list[str]]:
        r = appli.client.post(chemin, json=corps)
        return r.status_code, r.content, sorted(r.headers)

    inconnue = reponse("/connexion/lien", {"email": "awa@exemple.sn"})
    assert appli.courrier.envoyes == []
    nouvelle = reponse("/inscription", AWA)
    assert reponse("/inscription", AWA) == nouvelle
    assert reponse("/connexion/lien", {"email": "awa@exemple.sn"}) == inconnue
    assert inconnue[0] == 202
    assert len(appli.courrier.envoyes) == 3


def test_un_mail_en_panne_ne_change_pas_la_reponse(appli: Appli) -> None:
    appli.courrier.en_panne = True
    assert appli.client.post("/inscription", json=AWA).status_code == 202


@pytest.mark.parametrize("jeton", ["invente", "", "x" * 101])
def test_un_lien_invalide_n_ouvre_rien(appli: Appli, jeton: str) -> None:
    reponse = appli.client.post("/connexion", json={"jeton": jeton})
    assert reponse.status_code in (400, 422)
    assert "set-cookie" not in reponse.headers


def test_trop_de_demandes() -> None:
    appli = Appli(maximum=2)
    statuts = [appli.client.post("/connexion/lien", json={"email": "a@exemple.sn"}).status_code for _ in range(3)]
    assert statuts == [202, 202, 429]
    reponse = appli.client.post("/inscription", json=AWA)  # la limite est commune
    assert reponse.status_code == 429
    assert 0 < int(reponse.headers["retry-after"]) <= 600
    assert appli.client.get("/connexion").status_code == 401  # les lectures ne sont pas bloquées


def test_un_autre_site_ne_peut_pas_agir_a_la_place_de_l_utilisateur(appli: Appli) -> None:
    for origine in ("https://pirate.example", "null", "http://jobbip.example"):
        assert appli.client.post("/inscription", json=AWA, headers={"Origin": origine}).status_code == 403
    assert not appli.depot.comptes
    reponse = appli.client.post("/inscription", json=AWA, headers={"Origin": SITE})
    assert reponse.status_code == 202
    assert reponse.headers["access-control-allow-origin"] == SITE
    assert reponse.headers["access-control-allow-credentials"] == "true"


def test_un_formulaire_html_est_refuse(appli: Appli) -> None:
    reponse = appli.client.post("/inscription", content=b'{"a": 1}', headers={"Content-Type": "text/plain"})
    assert reponse.status_code == 422


def test_un_json_mal_forme_est_refuse(appli: Appli) -> None:
    reponse = appli.client.post("/inscription", content=b'{"a": ', headers={"Content-Type": "application/json"})
    assert (reponse.status_code, reponse.json()) == (422, {"erreurs": {"corps": "Valeur refusée."}})


def test_un_corps_trop_lourd_est_refuse(appli: Appli) -> None:
    assert appli.client.post("/inscription", json={**AWA, "prenom": "A" * 20_000}).status_code == 413
    morceaux = appli.client.post("/inscription", content=iter([b"{}"]), headers={"Content-Type": "application/json"})
    assert morceaux.status_code == 411


def test_en_tetes_de_securite(appli: Appli) -> None:
    en_tetes = appli.client.get("/connexion").headers
    assert en_tetes["x-content-type-options"] == "nosniff"
    assert en_tetes["referrer-policy"] == "no-referrer"
    assert en_tetes["cache-control"] == "no-store"
    assert "default-src 'none'" in en_tetes["content-security-policy"]
    assert "max-age=" in en_tetes["strict-transport-security"]


def test_la_page_de_test_n_existe_qu_en_local(appli: Appli) -> None:
    assert [appli.client.get(x).status_code for x in ("/docs", "/redoc", "/openapi.json")] == [404] * 3
    local = Appli(site="http://localhost:3000").client
    assert local.get("/docs").status_code == 200
    schema = local.get("/openapi.json").json()["components"]["schemas"]["InscriptionEntree"]["properties"]
    assert "comptabilite" in schema["metier"]["enum"]
    memes = {"Origin": "https://api.jobbip.example"}  # /docs appelle l'API depuis sa propre adresse
    assert local.post("/inscription", json=AWA, headers=memes).status_code == 202


def test_base_en_panne(appli: Appli, monkeypatch: pytest.MonkeyPatch) -> None:
    def panne(*_: object) -> None:
        raise DepotIndisponible("connexion refusée sur 127.0.0.1")

    monkeypatch.setattr(appli.depot, "inscrire", panne)
    monkeypatch.setattr(appli.depot, "utilisateur", panne)
    reponse = appli.client.post("/inscription", json=AWA)
    assert reponse.status_code == 503
    assert "127.0.0.1" not in reponse.text
    appli.client.cookies.set("__Host-session", "x")
    assert appli.client.get("/connexion").status_code == 503  # en cas de doute, pas d'accès


def test_aucune_donnee_personnelle_dans_les_logs(appli: Appli, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    appli.client.post("/inscription", json=AWA)
    appli.client.post("/inscription", json={**AWA, "ville": "Paris"})
    appli.client.post("/connexion", json={"jeton": appli.dernier_jeton()})
    appli.client.post("/connexion", json={"jeton": "invente"})
    journal = "\n".join(x.getMessage() for x in caplog.records if x.name.startswith("jobbip"))
    assert "connexion" in journal
    assert not re.search(r"awa|exemple\.sn|testclient|invente", journal, re.I)
    assert appli.dernier_jeton() not in journal


def test_whatsapp_demande_un_numero() -> None:
    appli = Appli()
    sans = appli.client.post("/inscription", json={**AWA, "canal": "whatsapp"})
    assert sans.json() == {"erreurs": {"telephone": "Écris un numéro à 9 chiffres, comme 77 000 00 00."}}
    corps = {**AWA, "canal": "whatsapp", "telephone": "77 000 00 00"}
    assert appli.client.post("/inscription", json=corps).status_code == 202
    (compte,) = appli.depot.comptes.values()
    assert (compte.canal, compte.telephone) == ("whatsapp", "+221770000000")

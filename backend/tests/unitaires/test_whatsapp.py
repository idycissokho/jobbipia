"""L'API de Meta : ce qu'on lui envoie, ce qu'on accepte d'elle."""

import hashlib
import hmac
import json
import logging
from datetime import datetime
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from jobbip.api.dependances import Services
from jobbip.api.main import creer_application
from jobbip.bipeur.canaux.whatsapp import CanalWhatsApp
from jobbip.bipeur.service import Bipeur
from jobbip.comptes import Comptes
from jobbip.config import AccesWhatsApp, Configuration
from jobbip.domaine.contacts import Reglages, numero_senegalais
from jobbip.domaine.ports import DepotIndisponible, DestinataireRefuse, EnvoiImpossible, EnvoiIncertain
from jobbip.recherche import Recherche
from tests.faux_comptes import (
    FausseMessagerie,
    FausseVitrine,
    FauxContacts,
    FauxCourrier,
    FauxDepot,
    FauxEnvois,
    FauxProfils,
    FauxSignalements,
)
from tests.unitaires.test_bipeur import BIP

META: dict[str, Any] = {
    "whatsapp_jeton": "jeton-secret",
    "whatsapp_secret": "cle-secrete",
    "whatsapp_verification": "mot-choisi",
    "whatsapp_numero_id": "106540352242922",
    "whatsapp_numero": "221330000000",
}
ACCES = AccesWhatsApp(
    SecretStr("jeton-secret"), SecretStr("s"), SecretStr("v"), "106540352242922", "221330000000", "bip_offre", "v26.0"
)
SITE = "https://jobbip.example"


def canal(reponse: httpx.Response | Exception, vues: list[httpx.Request] | None = None) -> CanalWhatsApp:
    def repondre(requete: httpx.Request) -> httpx.Response:
        if vues is not None:
            vues.append(requete)
        if isinstance(reponse, Exception):
            raise reponse
        return reponse

    return CanalWhatsApp(ACCES, httpx.MockTransport(repondre))


def test_le_bip_part_avec_le_modele_valide() -> None:
    vues: list[httpx.Request] = []
    canal(httpx.Response(200, json={"messages": [{"id": "wamid.1"}]}), vues).envoyer(BIP)
    (requete,) = vues
    assert str(requete.url) == "https://graph.facebook.com/v26.0/106540352242922/messages"
    assert requete.headers["authorization"] == "Bearer jeton-secret"
    corps = json.loads(requete.content)
    assert (corps["to"], corps["type"]) == ("+221770000000", "template")
    modele = corps["template"]
    assert (modele["name"], modele["language"]) == ("bip_offre", {"code": "fr"})
    texte, bouton = modele["components"]
    assert [p["text"] for p in texte["parameters"]][:3] == ["Awa", "82", "Comptable"]
    assert bouton["parameters"] == [{"type": "text", "text": "1"}]


@pytest.mark.parametrize(
    ("reponse", "attendue"),
    [
        (httpx.Response(401, json={"error": {"code": 190, "message": "+221770000000"}}), EnvoiImpossible),
        (httpx.Response(500, json={"error": {"code": 131000}}), EnvoiImpossible),
        (httpx.Response(400, json={"error": {"code": 131026}}), DestinataireRefuse),
        (httpx.Response(504, text="<html>"), EnvoiIncertain),
        (httpx.ConnectError("x"), EnvoiImpossible),
        (httpx.ReadTimeout("x"), EnvoiIncertain),
    ],
)
def test_les_pannes_sont_distinguees(reponse: httpx.Response | Exception, attendue: type[Exception]) -> None:
    with pytest.raises(attendue) as erreur:
        canal(reponse).envoyer(BIP)
    assert "77" not in str(erreur.value)
    assert "jeton" not in str(erreur.value)


@pytest.mark.parametrize("ecrit", ["77 000 00 00", "770000000", "+221 77 000 00 00", "00221770000000", "77-000-00-00"])
def test_numeros_acceptes(ecrit: str) -> None:
    assert numero_senegalais(ecrit) == "+221770000000"


@pytest.mark.parametrize("ecrit", ["", "77 000 00", "33 800 00 00", "+33612345678", "7700000001", "77000000a"])
def test_numeros_refuses(ecrit: str) -> None:
    assert numero_senegalais(ecrit) is None


class Appli:
    def __init__(self, contacts: FauxContacts | None = None, **config: str) -> None:
        self.contacts = contacts or FauxContacts(Reglages("whatsapp", "+221770000000", code="ab12cd34"))
        self.depot, self.messagerie = FauxDepot(), FausseMessagerie()
        services = Services(
            Comptes(self.depot, FauxCourrier(), SITE),
            FauxProfils(),
            Recherche(FauxProfils(), FausseVitrine()),
            self.contacts,
            FauxSignalements(),
            Bipeur(FauxEnvois(), Recherche(FauxProfils(), FausseVitrine()), {}),
            messagerie=self.messagerie,
        )
        valeurs: dict[str, Any] = {"database_url": "postgresql://x@localhost/x", "url_site": SITE, **config}
        self.client = TestClient(creer_application(Configuration(_env_file=None, **valeurs), services))

    def recevoir(self, corps: object, cle: str = META["whatsapp_secret"]) -> int:
        brut = json.dumps(corps).encode()
        signature = "sha256=" + hmac.new(cle.encode(), brut, hashlib.sha256).hexdigest()
        reponse = self.client.post("/whatsapp/webhook", content=brut, headers={"X-Hub-Signature-256": signature})
        return int(reponse.status_code)


def message(texte: str, de: str = "221770000000") -> dict[str, Any]:
    recu = {"from": de, "id": "wamid.1", "type": "text", "text": {"body": texte}}
    return {"entry": [{"changes": [{"field": "messages", "value": {"messages": [recu]}}]}]}


def test_meta_verifie_l_adresse_une_fois() -> None:
    client = Appli(**META).client
    demande = {"hub.mode": "subscribe", "hub.challenge": "1158201444", "hub.verify_token": "mot-choisi"}
    reponse = client.get("/whatsapp/webhook", params=demande)
    assert (reponse.status_code, reponse.text) == (200, "1158201444")
    assert client.get("/whatsapp/webhook", params={**demande, "hub.verify_token": "é"}).status_code == 403
    assert client.get("/whatsapp/webhook").status_code == 403


def test_le_code_recu_confirme_le_numero() -> None:
    appli = Appli(**META)
    assert appli.recevoir(message("JobBip AB12CD34")) == 200
    assert appli.contacts.appels == [("confirmer", "+221770000000", "ab12cd34")]


@pytest.mark.parametrize("texte", ["STOP", "stop.", " Arrêter ", "Arrêt !"])
def test_stop_arrete_les_bips(texte: str) -> None:
    appli = Appli(**META)
    appli.recevoir(message(texte))
    assert appli.contacts.appels == [("arreter_numero", "+221770000000")]


def test_un_message_mal_signe_est_refuse() -> None:
    appli = Appli(**META)
    assert appli.recevoir(message("STOP"), cle="autre") == 403
    assert appli.client.post("/whatsapp/webhook", json=message("STOP")).status_code == 403
    assert appli.contacts.appels == []


@pytest.mark.parametrize(
    "corps",
    [
        [],
        {},
        {"entry": [{}]},
        {"entry": [{"changes": [{"value": None}]}]},
        {"entry": [{"changes": [{"value": {"messages": [None, {"from": "1", "type": "image"}]}}]}]},
        message("Bonjour, je cherche du travail"),
    ],
)
def test_le_reste_est_ignore_sans_erreur(corps: object) -> None:
    appli = Appli(**META)
    assert appli.recevoir(corps) == 200
    assert appli.contacts.appels == []


def test_un_bip_non_remis_est_note_sans_le_numero(caplog: pytest.LogCaptureFixture) -> None:
    statut = {"status": "failed", "recipient_id": "221770000000", "errors": [{"code": 131026}]}
    with caplog.at_level(logging.INFO):
        Appli(**META).recevoir({"entry": [{"changes": [{"value": {"statuses": [statut]}}]}]})
    assert "131026" in caplog.text
    assert "77000" not in caplog.text


def test_sans_les_cles_l_adresse_n_existe_pas() -> None:
    appli = Appli()
    assert appli.client.get("/whatsapp/webhook").status_code == 404
    assert appli.recevoir(message("STOP")) == 404


def test_ne_plus_recevoir_depuis_un_mail() -> None:
    appli, cle = Appli(), "00000000-0000-4000-8000-000000000001"
    un_clic = {"List-Unsubscribe": "One-Click"}  # ce qu'envoie Gmail
    assert appli.client.post(f"/arret/{cle}", data=un_clic).status_code == 204
    assert appli.contacts.appels == [("arreter", cle)]
    assert appli.client.post("/arret/123").status_code == 422
    assert appli.client.get(f"/arret/{cle}").status_code == 405  # un antivirus qui ouvre le lien n'arrête rien


def test_un_texte_part_dans_la_conversation_ouverte_par_la_personne() -> None:
    vues: list[httpx.Request] = []
    canal(httpx.Response(200, json={"messages": [{"id": "wamid.2"}]}), vues).envoyer_texte("+221770000000", "Bonjour")
    corps = json.loads(vues[0].content)
    assert corps == {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": "+221770000000",
        "type": "text",
        "text": {"body": "Bonjour", "preview_url": False},
    }


def test_un_texte_refuse_par_meta_leve_une_erreur_sans_le_numero() -> None:
    with pytest.raises(EnvoiImpossible) as erreur:
        canal(httpx.Response(400, json={"error": {"code": 131047}})).envoyer_texte("+221770000000", "Bonjour")
    assert "77000" not in str(erreur.value)


def test_lien_est_transmis_au_service_des_comptes() -> None:
    appli = Appli(**META)
    assert appli.recevoir(message(" lien ! ")) == 200
    assert appli.depot.liens_numero == ["+221770000000"]
    assert appli.contacts.appels == []


class ContactsEnPanne(FauxContacts):
    def arreter_numero(self, telephone: str, jour: datetime) -> None:
        raise DepotIndisponible("base en panne")


def test_base_en_panne_les_reponses_deja_pretes_partent_et_meta_reessaiera() -> None:
    appli = Appli(ContactsEnPanne(Reglages("whatsapp", "+221770000000", code="ab12cd34")), **META)
    deux = message("JobBip AB12CD34")
    deux["entry"][0]["changes"][0]["value"]["messages"] += message("STOP")["entry"][0]["changes"][0]["value"][
        "messages"
    ]
    assert appli.recevoir(deux) == 503
    ((telephone, texte),) = appli.messagerie.envoyes
    assert (telephone, texte.startswith("Merci Awa, ton numéro est confirmé.")) == ("+221770000000", True)


def test_oui_est_transmis_pour_confirmer_un_transfert() -> None:
    appli = Appli(**META)
    assert appli.recevoir(message("Oui !")) == 200
    assert appli.contacts.appels == [("transferer", "+221770000000")]

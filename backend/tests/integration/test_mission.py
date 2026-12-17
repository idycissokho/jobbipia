"""F23 : le compte créé avec le numéro WhatsApp, confirmé par la personne, et « LIEN » pour revenir."""

import hashlib
import hmac
import json
import logging
import re
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from jobbip.api.dependances import Services
from jobbip.api.limites import LimiteDebit
from jobbip.api.main import creer_application
from jobbip.bipeur.service import BilanBips, Bipeur
from jobbip.comptes import Comptes
from jobbip.config import Configuration
from jobbip.persistance.comptes import DepotComptesSQL
from jobbip.persistance.contacts import DepotContactsSQL, DepotEnvoisSQL
from jobbip.persistance.depots import DepotOffresSQL
from jobbip.persistance.profils import DepotProfilsSQL
from jobbip.persistance.signalements import DepotSignalementsSQL
from jobbip.persistance.vitrine import VitrineSQL
from jobbip.recherche import Recherche
from tests.faux_comptes import FausseMessagerie, FauxCanal, FauxCourrier
from tests.integration.test_profil_offres import lignes, offre

SITE = "https://jobbip.example"
NUMERO = "+221770000000"
META: dict[str, Any] = {
    "whatsapp_jeton": "jeton-secret",
    "whatsapp_secret": "cle-secrete",
    "whatsapp_verification": "mot-choisi",
    "whatsapp_numero_id": "106540352242922",
    "whatsapp_numero": "221330000000",
}
DEJA_RELIE = (
    "Ce numéro est déjà relié à un autre compte JobBip. Réponds OUI pour le relier à ce nouveau compte, "
    "à la place de l’ancien. Pour retrouver l’ancien, écris LIEN."
)
CONFIRMATION = "Merci Awa, ton numéro est confirmé. Je t’écris au plus une fois par jour. Réponds STOP pour arrêter."


def mission(prenom: str = "Awa", **change: Any) -> dict[str, Any]:
    return {
        "prenom": prenom,
        "metier": "comptabilite",
        "ville": "Dakar",
        "annees_experience": 3,
        "diplome": "bac+2",
        "contrats": ["cdi", "cdd", "freelance", "interim"],
        "seuil": 70,
        "heure_bip": 7,
        "telephone": "77 000 00 00",
        "accord": True,
        **change,
    }


def apres_les_bips() -> datetime:
    """Aujourd'hui à 19 h : toutes les heures de bip sont passées."""
    return datetime.now(UTC).replace(hour=19)


class Scene:
    def __init__(self, base: Engine, limite: LimiteDebit | None = None, meta: dict[str, Any] = META) -> None:
        self.base = base
        self.messagerie = FausseMessagerie()
        self.whatsapp, self.email = FauxCanal(), FauxCanal()
        profils = DepotProfilsSQL(base)
        self.bipeur = Bipeur(
            DepotEnvoisSQL(base),
            Recherche(profils, VitrineSQL(base)),
            {"whatsapp": self.whatsapp, "email": self.email},
            apres_les_bips,
        )
        services = Services(
            Comptes(DepotComptesSQL(base), FauxCourrier(), SITE),
            profils,
            Recherche(profils, VitrineSQL(base)),
            DepotContactsSQL(base),
            DepotSignalementsSQL(base),
            self.bipeur,
            messagerie=self.messagerie,
        )
        config = Configuration(_env_file=None, database_url="postgresql://x@localhost/x", url_site=SITE, **meta)
        self.application = creer_application(config, services, limite=limite)

    def visiteur(self) -> TestClient:
        return TestClient(self.application, base_url="https://api.jobbip.example")

    def commencer(self, prenom: str = "Awa", **change: Any) -> tuple[TestClient, str]:
        """La discussion avec Aïda jusqu'au numéro ; renvoie le client et le message à envoyer sur WhatsApp."""
        client = self.visiteur()
        reponse = client.post("/mission", json=mission(prenom, **change))
        assert reponse.status_code == 201, reponse.text
        lien = reponse.json()["lien_confirmation"]
        code = re.search(r"text=JobBip%20([0-9a-f]{8})$", lien)
        assert code, lien
        return client, f"JobBip {code[1]}"

    def ecrire(self, texte: str, de: str = "221770000000") -> None:
        """Un message reçu de ce numéro, signé comme par Meta."""
        recu = {"from": de, "id": "wamid.1", "type": "text", "text": {"body": texte}}
        brut = json.dumps({"entry": [{"changes": [{"value": {"messages": [recu]}}]}]}).encode()
        signature = "sha256=" + hmac.new(META["whatsapp_secret"].encode(), brut, hashlib.sha256).hexdigest()
        reponse = self.visiteur().post("/whatsapp/webhook", content=brut, headers={"X-Hub-Signature-256": signature})
        assert reponse.status_code == 200

    def valeur(self, sql: str) -> Any:
        with self.base.connect() as c:
            return c.scalar(text(sql))


@pytest.fixture
def scene(base: Engine) -> Scene:
    return Scene(base)


def test_la_mission_cree_un_compte_a_confirmer_et_une_session(scene: Scene) -> None:
    avant = datetime.now(UTC)
    awa, _ = scene.commencer()
    profil = awa.get("/profil").json()
    assert (profil["prenom"], profil["email"], profil["metier"], profil["ville"]) == (
        "Awa",
        None,
        "comptabilite",
        "Dakar",
    )
    assert "stage" not in profil["contrats"]  # comme un compte créé par le formulaire, à 3 ans d'expérience
    bips = awa.get("/bips").json()
    assert (bips["canal"], bips["telephone"], bips["telephone_confirme"]) == ("whatsapp", NUMERO, False)
    assert scene.valeur("SELECT confirme_le FROM utilisateurs") is None
    assert scene.valeur("SELECT consentement_le FROM utilisateurs") >= avant
    assert lignes(scene.base, "sessions") == 1


def test_la_mission_garde_tout_ce_que_la_personne_a_choisi(scene: Scene) -> None:
    awa, _ = scene.commencer(contrats=["stage", "cdd", "stage"], seuil=90, heure_bip=18, diplome="bac+3", ville=None)
    profil = awa.get("/profil").json()
    assert (profil["contrats"], profil["seuil"], profil["heure_bip"], profil["diplome"], profil["ville"]) == (
        ["stage", "cdd"],
        90,
        18,
        "bac+3",
        None,
    )


def test_aucun_bip_avant_le_code(scene: Scene) -> None:
    DepotOffresSQL(scene.base).synchroniser([offre(1)])
    scene.commencer()
    assert scene.bipeur.biper() == BilanBips(0, 0, 0)
    assert scene.whatsapp.recus == []


def test_le_code_envoye_depuis_le_numero_ouvre_le_compte(scene: Scene) -> None:
    DepotOffresSQL(scene.base).synchroniser([offre(1)])
    awa, code = scene.commencer()
    scene.ecrire(code)
    assert scene.valeur("SELECT confirme_le IS NOT NULL AND telephone_confirme_le IS NOT NULL FROM utilisateurs")
    assert scene.messagerie.envoyes == [(NUMERO, CONFIRMATION)]
    assert awa.get("/bips").json()["telephone_confirme"] is True
    assert scene.bipeur.biper() == BilanBips(1, 0, 0)
    assert scene.whatsapp.recus[0].destinataire.telephone == NUMERO


def test_le_code_d_un_autre_numero_ne_confirme_rien(scene: Scene) -> None:
    _, code = scene.commencer()
    scene.ecrire(code, de="221780000000")
    scene.ecrire("JobBip 00000000")
    assert scene.valeur("SELECT confirme_le FROM utilisateurs") is None
    assert scene.messagerie.envoyes == []


def test_lien_depuis_le_numero_confirme(scene: Scene) -> None:
    _, code = scene.commencer()
    scene.ecrire(code)
    scene.ecrire("Lien")
    telephone, message = scene.messagerie.envoyes[-1]
    assert telephone == NUMERO
    jeton = re.search(rf"{SITE}/connexion#jeton=([\w-]+)", message)
    assert jeton, message
    assert "15 minutes" in message
    autre_telephone = scene.visiteur()
    assert autre_telephone.post("/connexion", json={"jeton": jeton[1]}).status_code == 204
    assert autre_telephone.get("/profil").json()["prenom"] == "Awa"
    assert scene.visiteur().post("/connexion", json={"jeton": jeton[1]}).status_code == 400
    assert jeton[1] not in json.dumps(scene.valeur("SELECT json_agg(l) FROM liens_connexion l"))


@pytest.mark.parametrize("confirme", [False, True])
def test_lien_ne_repond_rien_a_un_numero_non_confirme(scene: Scene, confirme: bool) -> None:
    _, code = scene.commencer()
    if confirme:
        scene.ecrire(code)
        scene.messagerie.envoyes.clear()
        scene.ecrire("LIEN", de="221780000000")  # un autre numéro
    else:
        scene.ecrire("LIEN")
    assert scene.messagerie.envoyes == []
    assert lignes(scene.base, "liens_connexion") == 0


def test_peu_de_liens_par_heure(scene: Scene) -> None:
    _, code = scene.commencer()
    scene.ecrire(code)
    for _ in range(5):
        scene.ecrire("LIEN")
    assert len(scene.messagerie.envoyes) == 1 + 3


def test_un_numero_deja_confirme_ne_donne_aucun_acces(scene: Scene) -> None:
    _, code = scene.commencer("Awa")
    scene.ecrire(code)
    moussa = scene.visiteur()
    reponse = moussa.post("/mission", json=mission("Moussa"))
    assert reponse.status_code == 201
    assert reponse.json()["telephone_confirme"] is False  # rien ne dit que le numéro a déjà un compte
    assert moussa.get("/profil").json()["prenom"] == "Moussa"
    assert scene.valeur("SELECT prenom FROM utilisateurs WHERE telephone_confirme_le IS NOT NULL") == "Awa"


def test_le_dernier_qui_prouve_garde_le_numero_apres_avoir_repondu_oui(scene: Scene) -> None:
    """Nouveau téléphone ou numéro recyclé : l'ancien compte sans mail n'est plus joignable, il est effacé."""
    awa, code = scene.commencer("Awa")
    scene.ecrire(code)
    scene.messagerie.envoyes.clear()
    _, code_moussa = scene.commencer("Moussa")
    scene.ecrire(code_moussa)
    assert scene.messagerie.envoyes == [(NUMERO, DEJA_RELIE)]
    assert scene.valeur("SELECT prenom FROM utilisateurs WHERE telephone_confirme_le IS NOT NULL") == "Awa"
    scene.ecrire("Oui")
    assert scene.valeur("SELECT string_agg(prenom, ',') FROM utilisateurs") == "Moussa"
    assert scene.valeur("SELECT confirme_le IS NOT NULL AND transfert_demande_le IS NULL FROM utilisateurs")
    assert awa.get("/profil").status_code == 401
    assert scene.messagerie.envoyes[-1] == (NUMERO, CONFIRMATION.replace("Awa", "Moussa"))


def test_faire_envoyer_son_code_a_quelqu_un_ne_suffit_plus(scene: Scene) -> None:
    """Sans le OUI de la personne, son compte reste à elle."""
    _, code = scene.commencer("Awa")
    scene.ecrire(code)
    _, code_pirate = scene.commencer("Pirate")
    scene.ecrire(code_pirate)  # Awa a été trompée une fois
    scene.ecrire("OUI", de="221780000000")  # le pirate ne peut pas écrire depuis le numéro d'Awa
    assert scene.valeur("SELECT prenom FROM utilisateurs WHERE telephone_confirme_le IS NOT NULL") == "Awa"
    assert scene.valeur("SELECT confirme_le FROM utilisateurs WHERE prenom = 'Pirate'") is None


def test_oui_sans_demande_ou_trop_tard_ne_fait_rien(scene: Scene) -> None:
    _, code = scene.commencer("Awa")
    scene.ecrire(code)
    scene.messagerie.envoyes.clear()
    scene.ecrire("OUI")
    assert scene.messagerie.envoyes == []
    _, code_moussa = scene.commencer("Moussa")
    scene.ecrire(code_moussa)
    contacts = DepotContactsSQL(scene.base)
    assert contacts.transferer(NUMERO, datetime.now(UTC) + timedelta(minutes=16)) is None
    assert scene.valeur("SELECT prenom FROM utilisateurs WHERE telephone_confirme_le IS NOT NULL") == "Awa"
    assert contacts.transferer(NUMERO, datetime.now(UTC)) is not None


def test_un_compte_avec_mail_garde_son_compte_mais_pas_le_numero(scene: Scene) -> None:
    inscrit = scene.visiteur()
    corps = {
        "prenom": "Awa",
        "metier": "comptabilite",
        "email": "awa@exemple.sn",
        "annees_experience": 3,
        "consentement": True,
        "canal": "whatsapp",
        "telephone": "77 000 00 00",
    }
    assert inscrit.post("/inscription", json=corps).status_code == 202
    with scene.base.begin() as c:  # comme si le lien du mail avait été ouvert, puis le numéro confirmé
        c.execute(text("UPDATE utilisateurs SET confirme_le = now(), telephone_confirme_le = now()"))
    _, code = scene.commencer("Moussa")
    scene.ecrire(code)
    scene.ecrire("OUI")
    awa = scene.valeur("SELECT row(telephone, email)::text FROM utilisateurs WHERE prenom = 'Awa'")
    assert awa == "(,awa@exemple.sn)"


def test_un_compte_jamais_confirme_est_efface_apres_7_jours(scene: Scene) -> None:
    scene.commencer("Awa")
    _, code = scene.commencer("Moussa", telephone="78 000 00 00")
    scene.ecrire(code, de="221780000000")
    depot = DepotComptesSQL(scene.base)
    depot.purger(datetime.now(UTC) + timedelta(days=6))
    assert lignes(scene.base, "utilisateurs") == 2
    depot.purger(datetime.now(UTC) + timedelta(days=8))
    assert scene.valeur("SELECT string_agg(prenom, ',') FROM utilisateurs") == "Moussa"


@pytest.mark.parametrize(
    ("change", "champ"),
    [
        ({"telephone": "33 800 00 00"}, "telephone"),
        ({"telephone": None}, "telephone"),
        ({"accord": False}, "accord"),
        ({"metier": "astronaute"}, "metier"),
        ({"prenom": "<a href=x>"}, "prenom"),
        ({"email": "awa@exemple.sn"}, "email"),  # pas demandé par Aïda
        ({"heure_bip": 9}, "heure_bip"),
        ({"seuil": 60}, "seuil"),
        ({"contrats": []}, "contrats"),
        ({"contrats": ["esclavage"]}, "contrats"),
        ({"diplome": "doctorat"}, "diplome"),
    ],
)
def test_mission_refusee_sans_rien_enregistrer(scene: Scene, change: dict[str, Any], champ: str) -> None:
    reponse = scene.visiteur().post("/mission", json=mission(**change))
    assert reponse.status_code == 422
    assert champ in reponse.json()["erreurs"]
    assert lignes(scene.base, "utilisateurs") == 0
    assert "set-cookie" not in reponse.headers


def test_trop_de_missions_depuis_la_meme_adresse(base: Engine) -> None:
    scene = Scene(base, limite=LimiteDebit(2, 600))
    for _ in range(2):
        scene.commencer()
    assert scene.visiteur().post("/mission", json=mission()).status_code == 429


def test_ni_numero_ni_jeton_dans_les_journaux(scene: Scene, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.DEBUG):
        _, code = scene.commencer()
        scene.ecrire(code)
        scene.ecrire("LIEN")
    jeton = re.search(r"jeton=([\w-]+)", scene.messagerie.envoyes[-1][1])
    assert jeton
    for secret in ("770000000", "77 000", jeton[1], code.split()[1]):
        assert secret not in caplog.text


def test_sans_mail_whatsapp_reste_le_canal_et_le_numero_ne_change_pas(scene: Scene) -> None:
    """Le numéro sert à se connecter : le quitter rendrait le compte injoignable."""
    awa, code = scene.commencer()
    scene.ecrire(code)
    reglages = {"canal": "whatsapp", "telephone": "77 000 00 00", "actifs": True}
    refus = awa.put("/bips", json={**reglages, "canal": "email", "telephone": None})
    assert (refus.status_code, list(refus.json()["erreurs"])) == (422, ["canal"])
    refus = awa.put("/bips", json={**reglages, "telephone": "78 000 00 00"})
    assert (refus.status_code, list(refus.json()["erreurs"])) == (422, ["telephone"])
    assert awa.put("/bips", json={**reglages, "actifs": False}).json()["actifs"] is False
    assert scene.valeur("SELECT telephone_confirme_le IS NOT NULL FROM utilisateurs")


def test_sans_whatsapp_configure_la_mission_est_refusee_sans_rien_enregistrer(base: Engine) -> None:
    scene = Scene(base, meta={})
    reponse = scene.visiteur().post("/mission", json=mission())
    assert reponse.status_code == 503
    assert lignes(base, "utilisateurs") == 0


def test_merci_une_seule_fois(scene: Scene) -> None:
    _, code = scene.commencer()
    scene.ecrire(code)
    scene.ecrire(code)
    assert scene.messagerie.envoyes == [(NUMERO, CONFIRMATION)]


def test_pas_de_merci_a_qui_a_choisi_le_mail(scene: Scene) -> None:
    corps = {
        "prenom": "Awa",
        "metier": "comptabilite",
        "email": "awa@exemple.sn",
        "annees_experience": 3,
        "consentement": True,
        "telephone": "77 000 00 00",
    }
    assert scene.visiteur().post("/inscription", json=corps).status_code == 202
    with scene.base.begin() as c:
        c.execute(text("UPDATE utilisateurs SET confirme_le = now()"))
    code = scene.valeur("SELECT code_telephone FROM utilisateurs")
    scene.ecrire(f"JobBip {code}")
    assert scene.valeur("SELECT telephone_confirme_le IS NOT NULL FROM utilisateurs")
    assert scene.messagerie.envoyes == []

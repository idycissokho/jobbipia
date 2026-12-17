"""De l'inscription au bip, avec une vraie base."""

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import pytest
from sqlalchemy import Engine, text

from jobbip.bipeur.service import BilanBips, Bipeur
from jobbip.domaine.ports import EnvoiImpossible
from jobbip.persistance.contacts import DepotContactsSQL, DepotEnvoisSQL
from jobbip.persistance.profils import DepotProfilsSQL
from jobbip.persistance.signalements import DepotSignalementsSQL
from jobbip.persistance.vitrine import VitrineSQL
from jobbip.recherche import Recherche
from tests.faux_comptes import Horloge
from tests.integration.test_profil_offres import Appli, offre

NUMERO = "+221770000000"
MAINTENANT = datetime.now(UTC).replace(hour=19, minute=0)  # toutes les heures de bip sont passées
WHATSAPP: dict[str, Any] = {"canal": "whatsapp", "telephone": "77 000 00 00"}


class Scene(Appli):
    def __init__(self, base: Engine) -> None:
        super().__init__(base)
        self.contacts, self.envois = DepotContactsSQL(base), DepotEnvoisSQL(base)
        self.horloge = Horloge(MAINTENANT)
        recherche = Recherche(DepotProfilsSQL(base), VitrineSQL(base), self.horloge)
        self.bipeur = Bipeur(self.envois, recherche, {"whatsapp": self.whatsapp, "email": self.email}, self.horloge)

    def code(self, utilisateur: int = 1) -> str:
        reglages = self.contacts.lire(utilisateur)
        assert reglages
        assert reglages.code
        return reglages.code


@pytest.fixture
def scene(base: Engine) -> Scene:
    return Scene(base)


def test_de_l_inscription_au_bip_whatsapp(scene: Scene) -> None:
    scene.publier(offre(1))
    awa = scene.connecter(**WHATSAPP)
    reglages = awa.get("/bips").json()
    assert (reglages["telephone"], reglages["telephone_confirme"]) == (NUMERO, False)
    assert scene.contacts.confirmer(NUMERO, scene.code(), MAINTENANT)
    assert awa.get("/bips").json()["telephone_confirme"] is True
    assert scene.bipeur.biper() == BilanBips(1, 0, 0)
    assert scene.bipeur.biper() == BilanBips(0, 0, 0)
    (bip,) = scene.whatsapp.recus
    assert (bip.destinataire.telephone, bip.offre.titre) == (NUMERO, "Comptable")


def test_aucun_bip_a_un_compte_jamais_confirme(scene: Scene) -> None:
    scene.publier(offre(1))
    corps = {
        "prenom": "Awa",
        "metier": "comptabilite",
        "email": "awa@exemple.sn",
        "annees_experience": 3,
        "consentement": True,
        **WHATSAPP,
    }
    assert scene.visiteur().post("/inscription", json=corps).status_code == 202
    # même avec le bon code : c'est le lien du mail qui ouvre le compte
    assert not scene.contacts.confirmer(NUMERO, scene.code(), MAINTENANT)
    assert scene.bipeur.biper() == BilanBips(0, 0, 0)


def test_un_mauvais_code_ou_un_autre_numero_ne_confirme_rien(scene: Scene) -> None:
    scene.connecter(**WHATSAPP)
    assert not scene.contacts.confirmer(NUMERO, "00000000", MAINTENANT)
    assert not scene.contacts.confirmer("+221780000000", scene.code(), MAINTENANT)


def test_changer_de_numero_demande_une_nouvelle_confirmation(scene: Scene) -> None:
    awa = scene.connecter(**WHATSAPP)
    ancien = scene.code()
    scene.contacts.confirmer(NUMERO, ancien, MAINTENANT)
    meme = awa.put("/bips", json=WHATSAPP).json()
    assert meme["telephone_confirme"] is True
    autre = awa.put("/bips", json={**WHATSAPP, "telephone": "78 000 00 00"}).json()
    assert (autre["telephone"], autre["telephone_confirme"]) == ("+221780000000", False)
    assert scene.code() != ancien


def test_un_numero_squatte_revient_a_celui_qui_le_prouve(scene: Scene) -> None:
    scene.connecter("Moussa", **WHATSAPP)
    scene.connecter("Awa", **WHATSAPP)
    assert scene.contacts.confirmer(NUMERO, scene.code(2), MAINTENANT)
    moussa = scene.contacts.lire(1)
    assert moussa
    assert (moussa.telephone, moussa.telephone_confirme) == (None, False)


@pytest.mark.parametrize("moyen", ["stop", "mail", "profil"])
def test_arreter_puis_reprendre(scene: Scene, moyen: str) -> None:
    scene.publier(offre(1))
    awa = scene.connecter(**WHATSAPP)
    if moyen == "stop":
        scene.contacts.arreter_numero(NUMERO, MAINTENANT)
    elif moyen == "mail":
        with scene.base.connect() as c:
            cle = c.scalar(text("SELECT cle_arret FROM utilisateurs"))
        assert isinstance(cle, UUID)
        assert scene.visiteur().post(f"/arret/{cle}").status_code == 204
    else:
        awa.put("/bips", json={**WHATSAPP, "actifs": False})
    assert awa.get("/bips").json()["actifs"] is False
    assert scene.bipeur.biper() == BilanBips(0, 0, 0)
    awa.put("/bips", json=WHATSAPP)
    assert scene.bipeur.biper() == BilanBips(1, 0, 0)


def test_un_bip_par_jour_garanti_par_la_base(scene: Scene) -> None:
    scene.publier(offre(1), offre(2))
    scene.connecter()
    jour = MAINTENANT.date()
    assert scene.envois.reserver(1, 1, jour, "email", 80)
    assert not scene.envois.reserver(1, 2, jour, "email", 80)
    scene.envois.annuler(1, jour)
    assert scene.envois.reserver(1, 2, jour, "email", 80)
    scene.envois.confirmer(1, jour, MAINTENANT)
    scene.envois.annuler(1, jour)  # un bip parti ne s'annule plus
    assert scene.envois.a_eviter(1) == {2}
    assert scene.envois.destinataires(jour, 19) == []
    assert len(scene.envois.destinataires(jour + timedelta(days=1), 19)) == 1


@pytest.mark.parametrize(
    "corps", [{"canal": "whatsapp"}, {"canal": "whatsapp", "telephone": "123"}, {"canal": "pigeon"}]
)
def test_reglages_refuses(scene: Scene, corps: dict[str, str]) -> None:
    assert scene.connecter().put("/bips", json=corps).status_code == 422


def test_les_reglages_demandent_une_connexion(scene: Scene) -> None:
    assert scene.visiteur().get("/bips").status_code == 401
    assert scene.visiteur().put("/bips", json=WHATSAPP).status_code == 401


def test_une_offre_tres_signalee_n_est_plus_envoyee(scene: Scene) -> None:
    scene.publier(offre(1))
    scene.connecter("Awa")
    autres = [scene.connecter(p) for p in ("Moussa", "Fatou", "Ibou")]
    for _ in range(2):  # insister ne compte pas double
        assert autres[0].post("/offres/1/signalement").status_code == 204
    autres[1].post("/offres/1/signalement")
    assert (scene.envois.a_eviter(1), scene.envois.a_eviter(2)) == (set(), {1})
    autres[2].post("/offres/1/signalement")
    assert scene.envois.a_eviter(1) == {1}
    assert scene.bipeur.biper() == BilanBips(0, 4, 0)
    signalements = DepotSignalementsSQL(scene.base)
    assert [(o.id, o.nombre) for o in signalements.lister()] == [(1, 3)]
    assert signalements.effacer(1) == 3
    assert scene.envois.a_eviter(1) == set()


def test_signaler_demande_une_connexion_et_une_offre(scene: Scene) -> None:
    assert scene.visiteur().post("/offres/1/signalement").status_code == 401
    assert scene.connecter().post("/offres/99/signalement").status_code == 404


def test_me_l_envoyer_par_mail_ou_whatsapp(scene: Scene) -> None:
    scene.publier(offre(1), offre(2, metiers=("transport",)))
    awa = scene.connecter(**WHATSAPP)

    def demander(canal: str, numero: int = 1) -> tuple[int, str]:
        reponse = awa.post(f"/offres/{numero}/envoi", json={"canal": canal})
        return reponse.status_code, reponse.text

    assert demander("email")[0] == 204
    statut, texte = demander("whatsapp")
    assert (statut, "Confirme d'abord" in texte) == (409, True)
    scene.contacts.confirmer(NUMERO, scene.code(), MAINTENANT)
    assert demander("whatsapp")[0] == 204
    assert demander("email", 2)[0] == 409  # hors des critères
    scene.email.erreurs = [EnvoiImpossible("SMTPException")]
    assert demander("email")[0] == 503
    assert demander("email")[0] == 429
    assert (len(scene.email.recus), len(scene.whatsapp.recus)) == (1, 1)
    assert scene.visiteur().post("/offres/1/envoi", json={"canal": "email"}).status_code == 401
    assert scene.bipeur.biper() == BilanBips(1, 0, 0)  # le bip du jour reste possible


def test_le_bip_attend_l_heure_choisie(scene: Scene) -> None:
    scene.publier(offre(1))
    scene.connecter()
    with scene.base.begin() as c:
        c.execute(text("UPDATE profils SET heure_bip = 18"))
    scene.horloge.maintenant = MAINTENANT.replace(hour=13)
    assert scene.bipeur.biper() == BilanBips(0, 0, 0)
    assert scene.email.recus == []
    scene.horloge.maintenant = MAINTENANT.replace(hour=18)
    assert scene.bipeur.biper() == BilanBips(1, 0, 0)
    assert scene.bipeur.biper() == BilanBips(0, 0, 0)  # toujours un par jour

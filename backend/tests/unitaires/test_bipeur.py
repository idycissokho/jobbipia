"""Le bon bip, une fois par jour, jamais deux fois pour la même offre."""

from dataclasses import replace
from datetime import date
from uuid import UUID

import pytest

from jobbip.bipeur.canaux.email import CanalEmail
from jobbip.bipeur.messages import mail, valeurs_whatsapp
from jobbip.bipeur.service import PANNE, BilanBips, Bipeur
from jobbip.domaine.bips import Bip, Destinataire, NonEnvoyable
from jobbip.domaine.comparaison import Comparaison
from jobbip.domaine.comptes import Compte, Criteres
from jobbip.domaine.offres import OffreActive
from jobbip.domaine.ports import DestinataireRefuse, EnvoiImpossible, EnvoiIncertain
from jobbip.recherche import Recherche
from tests.faux_comptes import FausseVitrine, FauxCanal, FauxCourrier, FauxEnvois, FauxProfils, Horloge

CLE = UUID("00000000-0000-4000-8000-000000000001")
CRITERES = Criteres("Awa", ("comptabilite",), "Dakar", ("cdi", "stage"), 3, 3, 70)
OFFRE = OffreActive(
    id=1,
    lien="https://exemple.sn/1",
    source="Liggeybi",
    titre="Comptable",
    entreprise="Cabinet Exemple Audit",
    ville="Dakar",
    contrat="cdi",
    metiers=("comptabilite",),
    annees=3,
    diplome=3,
    date_limite=date(2026, 12, 20),
)
AWA = Destinataire(1, "Awa", "awa@exemple.sn", "whatsapp", "+221770000000", 70, CLE)


class Scene:
    def __init__(self, *personnes: Destinataire, offres: tuple[OffreActive, ...] = (OFFRE,), seuil: int = 70) -> None:
        self.envois = FauxEnvois(list(personnes))
        self.profils = FauxProfils({p.id: Compte(p.email, replace(CRITERES, seuil=seuil)) for p in personnes})
        self.vitrine, self.horloge = FausseVitrine(list(offres)), Horloge()
        self.whatsapp, self.email = FauxCanal(), FauxCanal()
        recherche = Recherche(self.profils, self.vitrine, self.horloge)
        self.bipeur = Bipeur(self.envois, recherche, {"whatsapp": self.whatsapp, "email": self.email}, self.horloge)


def test_une_offre_qui_correspond_part_seule_sur_whatsapp() -> None:
    s = Scene(AWA)
    assert s.bipeur.biper() == BilanBips(1, 0, 0)
    assert [b.offre.id for b in s.whatsapp.recus] == [1]
    assert s.email.recus == []
    assert s.envois.confirmes == {(1, s.horloge().date()): s.horloge()}


def test_un_seul_bip_par_jour_et_jamais_deux_fois_la_meme_offre() -> None:
    s = Scene(AWA, offres=(OFFRE, replace(OFFRE, id=2, annees=4)))
    for _ in range(3):
        s.bipeur.biper()
    assert [b.offre.id for b in s.whatsapp.recus] == [1]
    s.horloge.avancer(days=1)
    s.bipeur.biper()
    s.horloge.avancer(days=1)
    assert s.bipeur.biper() == BilanBips(0, 1, 0)
    assert [b.offre.id for b in s.whatsapp.recus] == [1, 2]


@pytest.mark.parametrize(
    ("offre", "seuil"),
    [
        (replace(OFFRE, metiers=("transport",)), 70),
        (replace(OFFRE, ville="Thiès"), 70),
        (replace(OFFRE, annees=9), 70),  # sous 70 %
        (replace(OFFRE, annees=None, diplome=None), 100),  # sous le seuil choisi
    ],
)
def test_rien_pour_toi_aucun_message(offre: OffreActive, seuil: int) -> None:
    s = Scene(replace(AWA, seuil=seuil), offres=(offre,), seuil=seuil)
    assert s.bipeur.biper() == BilanBips(0, 1, 0)
    assert s.whatsapp.recus == s.email.recus == []


def test_numero_non_confirme_ou_whatsapp_absent_le_mail_prend_le_relais() -> None:
    s = Scene(replace(AWA, telephone=None))
    s.bipeur.biper()
    assert len(s.email.recus) == 1
    sans = Scene(AWA)
    canal = FauxCanal()
    recherche = Recherche(sans.profils, sans.vitrine, sans.horloge)
    Bipeur(sans.envois, recherche, {"email": canal}, sans.horloge).biper()
    assert len(canal.recus) == 1


def test_le_bip_attend_l_heure_choisie_puis_part_au_premier_passage() -> None:
    s = Scene(replace(AWA, heure_bip=18))
    assert s.bipeur.biper() == BilanBips(0, 0, 0)  # 8 h
    s.horloge.avancer(hours=11)  # 19 h : le passage de 18 h a été manqué
    assert s.bipeur.biper() == BilanBips(1, 0, 0)
    assert s.bipeur.biper() == BilanBips(0, 0, 0)


def test_un_echec_est_retente_sans_doublon() -> None:
    s = Scene(AWA)
    s.whatsapp.erreurs = [EnvoiImpossible("Meta répond 401")]
    assert s.bipeur.biper() == BilanBips(0, 0, 1)
    assert s.bipeur.biper() == BilanBips(1, 0, 0)
    assert len(s.whatsapp.recus) == 1


def test_un_envoi_incertain_n_est_pas_refait() -> None:
    s = Scene(AWA)
    s.whatsapp.erreurs = [EnvoiIncertain("ReadTimeout")]
    assert s.bipeur.biper() == BilanBips(0, 0, 1)
    assert s.bipeur.biper() == BilanBips(0, 0, 0)


def test_un_canal_en_panne_est_laisse_tranquille() -> None:
    personnes = [replace(AWA, id=i) for i in range(1, PANNE + 4)]
    s = Scene(*personnes, replace(AWA, id=99, canal="email"))
    s.whatsapp.erreurs = [EnvoiImpossible("ConnectError")] * PANNE
    assert s.bipeur.biper() == BilanBips(1, 0, PANNE + 3)
    assert (s.whatsapp.recus, len(s.email.recus)) == ([], 1)


def test_des_numeros_refuses_n_arretent_pas_le_canal() -> None:
    s = Scene(*[replace(AWA, id=i) for i in range(1, PANNE + 2)])
    s.whatsapp.erreurs = [DestinataireRefuse("Meta répond 400, code 131026")] * PANNE
    assert s.bipeur.biper() == BilanBips(1, 0, PANNE)


def test_deux_passages_en_meme_temps_un_seul_envoie() -> None:
    s = Scene(AWA)
    s.envois.reserver(1, 1, s.horloge().date(), "whatsapp", 100)
    s.envois.destinataires = lambda jour, heure: [AWA]  # type: ignore[method-assign]  # la liste avait été lue avant
    s.envois.a_eviter = lambda utilisateur: set()  # type: ignore[method-assign]
    s.bipeur.biper()
    assert s.whatsapp.recus == []


BIP = Bip(AWA, OFFRE, Comparaison(82, (), ("4 ans d'expérience demandés", "Bac+5 demandé"), ()))


def test_le_mail_dit_l_essentiel() -> None:
    m = mail(BIP, "https://jobbip.example")
    assert m.objet == "Pour toi : Comptable à Dakar, 82 %"
    for morceau in (
        "Bonjour Awa",
        "82 %",
        "Comptable (CDI), Cabinet Exemple Audit, Dakar.",
        "Tu as jusqu’au 20 décembre.",
        "Il te manque : 4 ans d'expérience demandés, Bac+5 demandé.",
        "https://jobbip.example/offres/1",
        f"https://jobbip.example/arret#cle={CLE}",
    ):
        assert morceau in m.texte
    assert m.arret == f"https://jobbip.example/api/arret/{CLE}"


def test_un_titre_piege_reste_du_texte() -> None:
    piege = replace(BIP, offre=replace(OFFRE, titre="<img src=x>\nBcc: a@b.c " + "x" * 500, date_limite=None))
    m = mail(piege, "https://jobbip.example")
    assert m.html
    assert "<img" not in m.html
    assert "\n" not in m.objet
    assert "Date limite : non précisée." in m.texte
    valeurs = valeurs_whatsapp(piege)
    assert all(0 < len(v) <= 200 and "\n" not in v for v in valeurs)


def test_les_valeurs_du_modele_whatsapp() -> None:
    sans_manque = replace(BIP, comparaison=Comparaison(100, (), (), ()))
    assert valeurs_whatsapp(sans_manque) == [
        "Awa",
        "100",
        "Comptable",
        "Cabinet Exemple Audit, Dakar",
        "Jusqu’au 20 décembre",
        "rien",
    ]


def test_ce_qu_on_ne_sait_pas_est_dit() -> None:
    def dernier(manque: tuple[str, ...], verifier: tuple[str, ...]) -> str:
        return valeurs_whatsapp(replace(BIP, comparaison=Comparaison(90, (), manque, verifier)))[-1]

    doutes = ("Expérience : non précisée", "Bac+3 demandé")
    assert dernier((), doutes) == "rien, mais à vérifier : expérience non précisée, Bac+3 demandé"
    assert dernier(("Bac+5 demandé",), doutes[:1]) == "Bac+5 demandé. À vérifier : expérience non précisée"


def test_le_canal_mail_passe_par_le_courrier() -> None:
    courrier = FauxCourrier()
    CanalEmail(courrier, "https://jobbip.example").envoyer(BIP)
    assert [m.destinataire for m in courrier.envoyes] == ["awa@exemple.sn"]


SANS_MAIL = replace(AWA, email=None)


def test_un_compte_sans_mail_est_bipe_sur_whatsapp_meme_s_il_preferait_le_mail() -> None:
    s = Scene(replace(SANS_MAIL, canal="email"))
    assert s.bipeur.biper() == BilanBips(1, 0, 0)
    assert len(s.whatsapp.recus) == 1


def test_sans_whatsapp_un_compte_sans_mail_est_saute_sans_reservation() -> None:
    s = Scene(SANS_MAIL)
    s.bipeur = Bipeur(s.envois, Recherche(s.profils, s.vitrine, s.horloge), {"email": s.email}, s.horloge)
    assert s.bipeur.biper() == BilanBips(0, 0, 0, injoignables=1)
    assert s.envois.lignes == {}
    assert s.email.recus == []


def test_me_l_envoyer_par_mail_sans_adresse_est_refuse() -> None:
    s = Scene(SANS_MAIL)
    with pytest.raises(NonEnvoyable, match="adresse mail"):
        s.bipeur.envoyer_une(1, 1, "email")

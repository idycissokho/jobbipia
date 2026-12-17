"""F27 : le métier écrit avec ses mots, reconnu par le dictionnaire, sans IA."""

import logging

import pytest

from jobbip.domaine.metiers import Dictionnaire, Proposition
from jobbip.domaine.ports import DepotIndisponible
from jobbip.matching import EXPRESSIONS
from jobbip.metiers import Metiers

AVEC_AJOUT = {**EXPRESSIONS, "agent de quai": "logistique"}


def test_un_metier_du_dictionnaire_est_reconnu() -> None:
    assert Dictionnaire(EXPRESSIONS).reconnaitre("Comptable").metier == "comptabilite"


def test_les_accents_et_les_majuscules_ne_comptent_pas() -> None:
    assert Dictionnaire(EXPRESSIONS).reconnaitre("  INFIRMIÈRE ").metier == "sante"


def test_une_phrase_avec_le_metier_dedans_est_reconnue() -> None:
    assert Dictionnaire(EXPRESSIONS).reconnaitre("je cherche un poste de chauffeur poids lourd").metier == "transport"


def test_une_expression_ajoutee_en_base_est_reconnue() -> None:
    assert Dictionnaire(EXPRESSIONS).reconnaitre("agent de quai").metier is None
    assert Dictionnaire(AVEC_AJOUT).reconnaitre("agent de quai").metier == "logistique"


def test_le_debut_d_un_metier_donne_des_propositions() -> None:
    reconnu = Dictionnaire(AVEC_AJOUT).reconnaitre("agent de")
    assert reconnu.metier is None
    assert Proposition("agent de quai", "logistique") in reconnu.propositions
    assert Proposition("agent de securite", "securite") in reconnu.propositions


def test_une_faute_de_frappe_donne_le_metier_proche() -> None:
    reconnu = Dictionnaire(EXPRESSIONS).reconnaitre("comptabe")
    assert reconnu.metier is None
    assert reconnu.propositions[0] == Proposition("comptable", "comptabilite")


def test_une_faute_dans_une_phrase_donne_aussi_le_metier_proche() -> None:
    reconnu = Dictionnaire(EXPRESSIONS).reconnaitre("chaufeur poids lourd")
    assert "transport" in {p.metier for p in reconnu.propositions}


def test_deux_metiers_dans_le_texte_ne_choisissent_pas_a_la_place_de_la_personne() -> None:
    reconnu = Dictionnaire(EXPRESSIONS).reconnaitre("vendeur ou chauffeur")
    assert reconnu.metier is None
    assert {"commercial", "transport"} <= {p.metier for p in reconnu.propositions}


def test_un_texte_inconnu_ne_donne_rien() -> None:
    reconnu = Dictionnaire(EXPRESSIONS).reconnaitre("xqzw plok")
    assert reconnu.metier is None
    assert reconnu.propositions == ()


@pytest.mark.parametrize("texte", ["", " ", "a", "!!"])
def test_un_texte_trop_court_ne_donne_rien(texte: str) -> None:
    reconnu = Dictionnaire(EXPRESSIONS).reconnaitre(texte)
    assert (reconnu.metier, reconnu.propositions) == (None, ())


def test_au_plus_cinq_propositions_sans_doublon() -> None:
    propositions = Dictionnaire(EXPRESSIONS).reconnaitre("ca").propositions
    assert 0 < len(propositions) <= 5
    assert len({p.expression for p in propositions}) == len(propositions)


class FauxDictionnaire:
    def __init__(self, ajouts: dict[str, str] | None = None, panne: bool = False) -> None:
        self.ajouts, self.panne, self.lectures = ajouts or {}, panne, 0

    def validees(self) -> dict[str, str]:
        self.lectures += 1
        if self.panne:
            raise DepotIndisponible("base injoignable")
        return dict(self.ajouts)


class Montre:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


def test_le_service_utilise_les_expressions_de_la_base() -> None:
    metiers = Metiers(FauxDictionnaire({"agent de quai": "logistique"}))
    assert metiers.reconnaitre("agent de quai").metier == "logistique"


def test_la_base_est_lue_au_plus_une_fois_par_periode() -> None:
    depot, montre = FauxDictionnaire(), Montre()
    metiers = Metiers(depot, duree=600, horloge=montre)
    metiers.reconnaitre("comptable")
    metiers.reconnaitre("chauffeur")
    assert depot.lectures == 1
    montre.t = 601
    metiers.reconnaitre("comptable")
    assert depot.lectures == 2


def test_base_en_panne_le_dictionnaire_du_code_sert(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    metiers = Metiers(FauxDictionnaire(panne=True))
    assert metiers.reconnaitre("comptable").metier == "comptabilite"
    assert "comptable" not in caplog.text  # le texte de la personne n'est jamais écrit


def test_base_en_panne_les_ajouts_deja_lus_restent() -> None:
    depot, montre = FauxDictionnaire({"agent de quai": "logistique"}), Montre()
    metiers = Metiers(depot, duree=600, horloge=montre)
    metiers.reconnaitre("x")
    depot.panne, montre.t = True, 601
    assert metiers.reconnaitre("agent de quai").metier == "logistique"


def test_sans_base_le_dictionnaire_du_code_sert() -> None:
    assert Metiers(None).reconnaitre("comptable").metier == "comptabilite"

"""F29 : le CV anonymisé lu par Gemini ; une réponse hors du schéma est refusée, une panne n'arrête rien."""

import json
from typing import Any

import httpx
import pytest

from jobbip.cv.gemini import LecteurGemini
from jobbip.domaine.cv import LectureIndisponible, ProfilLu

CLE = "cle-de-test-secrete"
PARCOURS = "EXPÉRIENCE\n2023 - 2025 : Commerciale terrain\nLANGUES\nFrançais, wolof"
BON = {
    "metier": "commerciale terrain",
    "annees": 2,
    "diplome": "bac",
    "competences": ["Prospection", "Excel"],
    "langues": ["Français", "Wolof"],
    "conseils": ["Donne un résultat en chiffres, comme « 40 clients suivis par mois »."],
}


def reponse(contenu: Any, statut: int = 200) -> httpx.Response:
    texte = contenu if isinstance(contenu, str) else json.dumps(contenu)
    return httpx.Response(statut, json={"candidates": [{"content": {"parts": [{"text": texte}]}}]})


def lecteur(repondre: Any, vues: list[httpx.Request] | None = None) -> LecteurGemini:
    def transport(requete: httpx.Request) -> httpx.Response:
        if vues is not None:
            vues.append(requete)
        resultat = repondre(requete) if callable(repondre) else repondre
        assert isinstance(resultat, httpx.Response)
        return resultat

    return LecteurGemini(CLE, "gemini-test", httpx.Client(transport=httpx.MockTransport(transport)))


def test_un_profil_lu() -> None:
    vues: list[httpx.Request] = []
    profil = lecteur(reponse(BON), vues).lire(PARCOURS)
    assert profil == ProfilLu(
        metier="commerciale terrain",
        annees=2,
        diplome="bac",
        competences=("Prospection", "Excel"),
        langues=("Français", "Wolof"),
        conseils=("Donne un résultat en chiffres, comme « 40 clients suivis par mois ».",),
    )
    (requete,) = vues
    assert requete.url.host == "generativelanguage.googleapis.com"
    assert requete.url.path == "/v1beta/models/gemini-test:generateContent"
    assert CLE not in str(requete.url)  # la clé passe dans un en-tête, jamais dans l'adresse
    assert requete.headers["x-goog-api-key"] == CLE
    corps = json.loads(requete.content)
    assert PARCOURS in corps["contents"][0]["parts"][0]["text"]
    assert corps["generationConfig"]["responseMimeType"] == "application/json"


def test_diplome_inconnu() -> None:
    assert lecteur(reponse({**BON, "diplome": "inconnu"})).lire(PARCOURS).diplome is None


def test_un_texte_trop_long_ou_vide_est_raccourci_sans_tout_refuser() -> None:
    profil = lecteur(
        reponse(
            {
                **BON,
                "metier": "  ",
                "competences": ["Prospection", "", "  ", "y" * 200, *[f"outil {i}" for i in range(10)]],
                "langues": ["Français", ""],
                "conseils": ["a", "b", "c", "d", "mot " * 100],
            }
        )
    ).lire(PARCOURS)
    assert profil.metier == ""  # la personne choisit son métier sur l'écran suivant
    assert profil.competences[0] == "Prospection" and len(profil.competences) == 8
    assert all(0 < len(c) <= 80 for c in profil.competences)
    assert profil.langues == ("Français",)
    assert profil.conseils == ("a", "b", "c")


def test_le_schema_borne_les_textes() -> None:
    vues: list[httpx.Request] = []
    lecteur(reponse(BON), vues).lire(PARCOURS)
    schema = json.loads(vues[0].content)["generationConfig"]["responseSchema"]["properties"]
    assert schema["metier"]["maxLength"] == 80
    assert schema["competences"]["items"]["maxLength"] == 80
    assert schema["conseils"]["items"]["maxLength"] == 300


@pytest.mark.parametrize(
    "contenu",
    [
        {**BON, "annees": 99},
        {**BON, "annees": "2"},
        {**BON, "diplome": "doctorat honoris"},
        {**BON, "en_plus": "rien"},
        {k: v for k, v in BON.items() if k != "langues"},
        "pas du JSON",
    ],
)
def test_une_reponse_hors_du_schema_est_refusee(contenu: Any) -> None:
    with pytest.raises(LectureIndisponible):
        lecteur(reponse(contenu)).lire(PARCOURS)


@pytest.mark.parametrize(
    "panne",
    [
        httpx.Response(429, json={"error": {"message": "quota"}}),
        httpx.Response(500),
        httpx.Response(200, json={"candidates": []}),
        httpx.Response(200, json={"promptFeedback": {"blockReason": "SAFETY"}}),
    ],
)
def test_une_panne_de_gemini(panne: httpx.Response) -> None:
    with pytest.raises(LectureIndisponible) as erreur:
        lecteur(panne).lire(PARCOURS)
    assert CLE not in str(erreur.value)


def test_gemini_injoignable() -> None:
    def coupe(requete: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("délai dépassé", request=requete)

    with pytest.raises(LectureIndisponible):
        lecteur(coupe).lire(PARCOURS)

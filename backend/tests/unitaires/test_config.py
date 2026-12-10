"""Configuration : lue dans .env, claire quand il manque quelque chose, muette sur les secrets."""

from pathlib import Path

import pytest

from jobbip.config import ConfigurationInvalide, lire_configuration

URL = "postgresql://jobbip:motdepasse-fictif@localhost/jobbip"
VARIABLES = ("DATABASE_URL", "GROQ_API_KEY", "GROQ_MODEL", "GROQ_MAX_REQUETES_PAR_JOUR")


@pytest.fixture(autouse=True)
def sans_variables_de_la_machine(monkeypatch: pytest.MonkeyPatch) -> None:
    for nom in VARIABLES:
        monkeypatch.delenv(nom, raising=False)


def fichier_env(dossier: Path, *lignes: str) -> Path:
    chemin = dossier / "reglages"
    chemin.write_text("\n".join(lignes), encoding="utf-8")
    return chemin


@pytest.mark.parametrize("lignes", [(), ("DATABASE_URL=",)])
def test_variable_obligatoire_absente_ou_vide_donne_un_message_clair(tmp_path: Path, lignes: tuple[str, ...]) -> None:
    with pytest.raises(ConfigurationInvalide) as erreur:
        lire_configuration(fichier_env(tmp_path, *lignes))
    assert "DATABASE_URL" in str(erreur.value)
    assert ".env" in str(erreur.value)


def test_groq_est_facultatif(tmp_path: Path) -> None:
    config = lire_configuration(fichier_env(tmp_path, f"DATABASE_URL={URL}", "GROQ_API_KEY="))
    assert config.groq_api_key is None
    assert config.groq_max_requetes_par_jour == 20


def test_les_valeurs_du_fichier_sont_lues(tmp_path: Path) -> None:
    config = lire_configuration(
        fichier_env(
            tmp_path,
            f"DATABASE_URL={URL}",
            "GROQ_API_KEY=cle-fictive",
            "GROQ_MODEL=un-modele",
            "GROQ_MAX_REQUETES_PAR_JOUR=5",
            "VARIABLE_INCONNUE=ignoree",
        )
    )
    assert config.database_url.get_secret_value() == URL
    assert config.groq_api_key is not None and config.groq_api_key.get_secret_value() == "cle-fictive"
    assert (config.groq_model, config.groq_max_requetes_par_jour) == ("un-modele", 5)


def test_les_secrets_ne_sont_jamais_affiches(tmp_path: Path) -> None:
    config = lire_configuration(fichier_env(tmp_path, f"DATABASE_URL={URL}", "GROQ_API_KEY=cle-fictive"))
    affichage = f"{config} {config!r}"
    assert "motdepasse-fictif" not in affichage
    assert "cle-fictive" not in affichage


@pytest.mark.parametrize(
    ("ligne", "nom"),
    [
        ("DATABASE_URL=mysql://u:motdepasse-fictif@localhost/x", "DATABASE_URL"),
        ("GROQ_MAX_REQUETES_PAR_JOUR=21", "GROQ_MAX_REQUETES_PAR_JOUR"),
        ("GROQ_MAX_REQUETES_PAR_JOUR=beaucoup", "GROQ_MAX_REQUETES_PAR_JOUR"),
    ],
)
def test_valeur_invalide_nommee_sans_etre_affichee(tmp_path: Path, ligne: str, nom: str) -> None:
    with pytest.raises(ConfigurationInvalide) as erreur:
        lire_configuration(fichier_env(tmp_path, f"DATABASE_URL={URL}", ligne))
    assert nom in str(erreur.value)
    assert "motdepasse-fictif" not in str(erreur.value)
    assert erreur.value.__context__ is None  # la trace ne doit pas montrer l'erreur d'origine

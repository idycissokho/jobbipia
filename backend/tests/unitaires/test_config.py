"""Configuration : lue dans .env, claire quand il manque quelque chose, muette sur les secrets."""

from pathlib import Path

import pytest

from jobbip.config import ConfigurationInvalide, lire_configuration

URL = "postgresql://jobbip:motdepasse-fictif@localhost/jobbip"
VARIABLES = (
    "DATABASE_URL",
    "GROQ_API_KEY",
    "GROQ_MODEL",
    "GROQ_MAX_REQUETES_PAR_JOUR",
    "URL_SITE",
    "SMTP_HOTE",
    "SMTP_PORT",
    "GEMINI_API_KEY",
    "GEMINI_MODELE",
    "CV_CLE",
)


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


@pytest.mark.parametrize(
    ("site", "local"),
    [("http://localhost:3000", True), ("http://127.0.0.1:3000", True), ("https://jobbip.example/", False)],
)
def test_adresse_du_site(tmp_path: Path, site: str, local: bool) -> None:
    config = lire_configuration(fichier_env(tmp_path, f"DATABASE_URL={URL}", f"URL_SITE={site}"))
    assert (config.url_site, config.en_local) == (site.rstrip("/"), local)


@pytest.mark.parametrize("site", ["http://jobbip.example", "jobbip.example", "https://jobbip.example/page"])
def test_hors_de_cette_machine_le_site_est_en_https(tmp_path: Path, site: str) -> None:
    with pytest.raises(ConfigurationInvalide, match="URL_SITE"):
        lire_configuration(fichier_env(tmp_path, f"DATABASE_URL={URL}", f"URL_SITE={site}"))


def test_le_mot_de_passe_smtp_est_masque(tmp_path: Path) -> None:
    config = lire_configuration(fichier_env(tmp_path, f"DATABASE_URL={URL}", "SMTP_MOT_DE_PASSE=smtp-fictif"))
    assert "smtp-fictif" not in repr(config)
    assert (config.smtp_hote, config.smtp_port) == ("127.0.0.1", 1025)


CLE_CV = "q83vEjRWeJq83vEjRWeJq83vEjRWeJq83vEjRWeJq80="


def test_lire_un_cv_est_facultatif(tmp_path: Path) -> None:
    config = lire_configuration(fichier_env(tmp_path, f"DATABASE_URL={URL}"))
    assert config.cv is None


def test_lire_un_cv_demande_les_deux_cles(tmp_path: Path) -> None:
    seule = lire_configuration(fichier_env(tmp_path, f"DATABASE_URL={URL}", "GEMINI_API_KEY=cle-fictive"))
    assert seule.cv is None
    config = lire_configuration(
        fichier_env(tmp_path, f"DATABASE_URL={URL}", "GEMINI_API_KEY=cle-fictive", f"CV_CLE={CLE_CV}")
    )
    assert config.cv is not None
    assert config.cv.modele == config.gemini_modele
    assert "cle-fictive" not in repr(config) and CLE_CV not in repr(config)


def test_une_cle_du_cv_refusee_est_nommee_sans_etre_affichee(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationInvalide) as erreur:
        lire_configuration(fichier_env(tmp_path, f"DATABASE_URL={URL}", "CV_CLE=trop-courte-pour-servir"))
    assert "CV_CLE" in str(erreur.value)
    assert "trop-courte-pour-servir" not in str(erreur.value)

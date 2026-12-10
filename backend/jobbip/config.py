"""Configuration de JobBip IA, lue une seule fois dans `.env` ou dans les variables d'environnement."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

FICHIER_ENV = Path(__file__).parents[2] / ".env"


class ConfigurationInvalide(Exception):
    """Une variable manque ou a une valeur refusée."""


class Configuration(BaseSettings):
    """Les secrets sont des `SecretStr` : ils s'affichent masqués dans les logs et les erreurs."""

    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
        env_ignore_empty=True,  # « GROQ_API_KEY= » compte comme absente
        extra="ignore",
        frozen=True,
        hide_input_in_errors=True,
    )

    database_url: SecretStr
    groq_api_key: SecretStr | None = None  # facultatif : tout fonctionne sans Groq
    groq_model: str = "openai/gpt-oss-20b"
    groq_max_requetes_par_jour: int = Field(default=20, ge=0, le=20)

    @field_validator("database_url")
    @classmethod
    def _base_postgresql(cls, valeur: SecretStr) -> SecretStr:
        if not valeur.get_secret_value().startswith(("postgresql://", "postgresql+psycopg://")):
            raise ValueError("doit commencer par postgresql://")
        return valeur


def lire_configuration(fichier: Path = FICHIER_ENV) -> Configuration:
    """Lit et vérifie la configuration ; l'erreur nomme les variables en cause, jamais leur valeur."""
    try:
        return Configuration(_env_file=fichier)
    except ValidationError as erreur:
        details = [
            f"- {str(e['loc'][0]).upper()} : {'absente' if e['type'] == 'missing' else e['msg']}"
            for e in erreur.errors(include_input=False, include_url=False)
        ]
    raise ConfigurationInvalide(
        f"Configuration à corriger dans {fichier.name} (modèle : .env.example)\n" + "\n".join(details)
    )


@lru_cache(maxsize=1)
def configuration() -> Configuration:
    """L'instance unique de l'application."""
    return lire_configuration()

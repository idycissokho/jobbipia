"""Configuration de JobBip IA, lue une seule fois dans `.env` ou dans les variables d'environnement."""

import hmac
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from pydantic import Field, HttpUrl, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from jobbip.cv.coffre import cle_valable

FICHIER_ENV = Path(__file__).parents[2] / ".env"
CETTE_MACHINE = {"localhost", "127.0.0.1"}


class ConfigurationInvalide(Exception):
    """Une variable manque ou a une valeur refusée."""


@dataclass(frozen=True, slots=True)
class AccesWhatsApp:
    """Ce que Meta donne pour un compte WhatsApp Business (docs/whatsapp.md)."""

    jeton: SecretStr
    secret: SecretStr  # « clé secrète » de l'application, pour reconnaître les messages de Meta
    verification: SecretStr  # mot choisi par Idy, recopié chez Meta
    numero_id: str
    numero: str  # celui auquel les gens écrivent, chiffres seulement
    modele: str
    version: str

    def verification_valable(self, recu: str) -> bool:
        return hmac.compare_digest(recu.encode(), self.verification.get_secret_value().encode())


@dataclass(frozen=True, slots=True)
class AccesCV:
    """Ce qu'il faut pour lire un CV (F29) : la clé Gemini et la clé qui chiffre les fichiers."""

    gemini: SecretStr
    modele: str
    cle: SecretStr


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
    url_site: str = "http://localhost:3000"  # adresse du site, mise dans les liens de connexion
    smtp_hote: str = "127.0.0.1"  # par défaut Mailpit (compose.yaml) : rien ne part sur Internet
    smtp_port: int = Field(default=1025, ge=1, le=65535)
    smtp_utilisateur: str | None = None
    smtp_mot_de_passe: SecretStr | None = None
    smtp_expediteur: str = "JobBip IA <bonjour@jobbip.localhost>"

    signalements_max: int = Field(default=3, ge=1)  # au-delà, une offre louche attend qu'Idy la vérifie
    whatsapp_jeton: SecretStr | None = None
    whatsapp_secret: SecretStr | None = None
    whatsapp_verification: SecretStr | None = None
    whatsapp_numero_id: str | None = Field(default=None, pattern=r"^\d{5,30}$")
    whatsapp_numero: str | None = Field(default=None, pattern=r"^\d{8,15}$")  # avec l'indicatif, sans « + »
    whatsapp_modele: str = "bip_offre"
    whatsapp_version: str = Field(default="v26.0", pattern=r"^v\d+\.\d+$")
    gemini_api_key: SecretStr | None = None  # facultatif : sans elle, la personne remplit son profil elle-même
    gemini_modele: str = Field(default="gemini-2.5-flash", pattern=r"^[a-z0-9.\-]{3,60}$")
    cv_cle: SecretStr | None = None  # 32 octets en base64 : chiffre les fichiers des CV gardés

    @field_validator("cv_cle")
    @classmethod
    def _cle_du_cv(cls, valeur: SecretStr | None) -> SecretStr | None:
        if valeur is not None and not cle_valable(valeur.get_secret_value()):
            raise ValueError("doit faire 32 octets en base64 (voir jobbip/cv/coffre.py)")
        return valeur

    @field_validator("database_url")
    @classmethod
    def _base_postgresql(cls, valeur: SecretStr) -> SecretStr:
        if not valeur.get_secret_value().startswith(("postgresql://", "postgresql+psycopg://")):
            raise ValueError("doit commencer par postgresql://")
        return valeur

    @field_validator("url_site")
    @classmethod
    def _site_sur(cls, valeur: str) -> str:
        """Sans https, le lien et le cookie de connexion pourraient être lus en route."""
        url = HttpUrl(valeur)
        if url.scheme != "https" and url.host not in CETTE_MACHINE:
            raise ValueError("doit commencer par https://")
        if url.path not in (None, "/") or url.query or url.fragment or url.username:
            raise ValueError("doit s'arrêter au nom du site, comme https://exemple.sn")
        return str(url).rstrip("/")

    @property
    def whatsapp(self) -> AccesWhatsApp | None:
        """None tant que les cinq valeurs de Meta ne sont pas toutes là : les bips partent alors par mail."""
        jeton, secret, verification = self.whatsapp_jeton, self.whatsapp_secret, self.whatsapp_verification
        if not (jeton and secret and verification and self.whatsapp_numero_id and self.whatsapp_numero):
            return None
        return AccesWhatsApp(
            jeton,
            secret,
            verification,
            self.whatsapp_numero_id,
            self.whatsapp_numero,
            self.whatsapp_modele,
            self.whatsapp_version,
        )

    @property
    def cv(self) -> AccesCV | None:
        """None tant que la clé Gemini et la clé des fichiers ne sont pas toutes les deux là."""
        if self.gemini_api_key is None or self.cv_cle is None:
            return None
        return AccesCV(self.gemini_api_key, self.gemini_modele, self.cv_cle)

    @property
    def en_local(self) -> bool:
        """Vrai sur l'ordinateur de développement : page de test /docs, cookie sans https."""
        return HttpUrl(self.url_site).scheme == "http"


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

"""Configuration de l'application, lue depuis le fichier .env."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Base de données
    database_url: str
    db_echo: bool = False  # True pour afficher les requêtes SQL dans le terminal

    # Authentification JWT
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Chiffrement AES-256 (clé de 32 octets encodée en base64)
    aes_key: str

    # Collecteur périodique
    collector_enabled: bool = True
    collect_interval_seconds: int = 30
    metrics_retention_hours: int = 24  # au-delà, les anciennes mesures sont supprimées


settings = Settings()

"""Configuration centralisée, lue depuis les variables d'environnement (.env)."""

from functools import lru_cache

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "EventCheck API"
    database_url: str = "sqlite:///./eventcheck.db"

    jwt_secret: str = "dev-only-jwt-secret-change-me-local-only"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 120
    bcrypt_rounds: int = 12
    auth_rate_limit: int = 10  # tentatives max par IP et par route /auth
    auth_rate_window_seconds: int = 60
    qr_secret: str = "dev-only-qr-secret-change-me-local-only!"

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    open_meteo_url: str = "https://api.open-meteo.com/v1/forecast"
    weather_timeout_seconds: float = 3.0
    weather_cache_ttl_minutes: int = 180

    local_timezone: str = "Africa/Algiers"

    @field_validator("database_url")
    @classmethod
    def normalize_db_url(cls, v: str) -> str:
        """Neon/Supabase/Render donnent 'postgres://' ou 'postgresql://' :
        on force le driver psycopg v3 utilisé par SQLAlchemy."""
        if v.startswith("postgres://"):
            v = "postgresql://" + v[len("postgres://") :]
        if v.startswith("postgresql://"):
            v = "postgresql+psycopg://" + v[len("postgresql://") :]
        return v

    @model_validator(mode="after")
    def refuse_dev_secrets_on_real_db(self):
        """Sur PostgreSQL (prod/CI), on refuse de démarrer avec les secrets par défaut."""
        if not self.is_sqlite:
            for name in ("jwt_secret", "qr_secret"):
                value = getattr(self, name)
                if value.startswith("dev-only") or len(value) < 32:
                    raise ValueError(f"{name.upper()} doit être défini (32 caractères minimum)")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()

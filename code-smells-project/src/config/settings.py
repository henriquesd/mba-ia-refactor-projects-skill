"""Única fonte de configuração: lê variáveis de ambiente com defaults seguros para dev."""
import logging
import os
import secrets
from dataclasses import dataclass, field

APP_VERSION = "1.0.0"
DEFAULT_CORS_ORIGINS = "http://localhost:3000,http://127.0.0.1:3000"

logger = logging.getLogger(__name__)


def _bool(value):
    return value.strip().lower() in ("1", "true", "yes", "on")


def _lista(value):
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    SECRET_KEY: str
    DEBUG: bool = False
    HOST: str = "127.0.0.1"
    PORT: int = 5000
    DB_PATH: str = "loja.db"
    ENVIRONMENT: str = "development"
    TOKEN_MAX_AGE: int = 3600
    LOG_LEVEL: str = "INFO"
    SEED_ADMIN_PASSWORD: str = ""
    CORS_ORIGINS: list = field(default_factory=lambda: _lista(DEFAULT_CORS_ORIGINS))


def load_settings():
    secret_key = os.environ.get("SECRET_KEY", "")
    if not secret_key:
        secret_key = secrets.token_hex(32)
        logger.warning("SECRET_KEY não definida: usando chave aleatória (tokens expiram a cada reinício).")

    return Settings(
        SECRET_KEY=secret_key,
        DEBUG=_bool(os.environ.get("FLASK_DEBUG", "false")),
        HOST=os.environ.get("HOST", "127.0.0.1"),
        PORT=int(os.environ.get("PORT", "5000")),
        DB_PATH=os.environ.get("DB_PATH", "loja.db"),
        ENVIRONMENT=os.environ.get("APP_ENV", "development"),
        TOKEN_MAX_AGE=int(os.environ.get("TOKEN_MAX_AGE", "3600")),
        LOG_LEVEL=os.environ.get("LOG_LEVEL", "INFO").upper(),
        SEED_ADMIN_PASSWORD=os.environ.get("SEED_ADMIN_PASSWORD", ""),
        CORS_ORIGINS=_lista(os.environ.get("CORS_ORIGINS", DEFAULT_CORS_ORIGINS)),
    )

import os
import secrets


def _env_bool(name, default="false"):
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes")


class Settings:
    VERSION = "1.0.0"
    APP_ENV = os.environ.get("APP_ENV", "development")
    DEBUG = _env_bool("FLASK_DEBUG")
    HOST = os.environ.get("HOST", "127.0.0.1")
    PORT = int(os.environ.get("PORT", "5000"))
    DB_PATH = os.environ.get("DB_PATH", "loja.db")
    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*")

    # Secrets: no literal defaults. A missing SECRET_KEY gets a random value per boot.
    SECRET_KEY_GENERATED = not os.environ.get("SECRET_KEY")
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")

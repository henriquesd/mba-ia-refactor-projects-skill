import logging
import os
import secrets

from dotenv import load_dotenv

logger = logging.getLogger(__name__)

DEFAULT_CORS_ORIGINS = 'http://localhost:3000,http://127.0.0.1:3000'
DEFAULT_TOKEN_MAX_AGE = 8 * 60 * 60


def _as_bool(value):
    return str(value).strip().lower() in ('1', 'true', 'yes', 'on')


def _split_csv(value):
    return [item.strip() for item in value.split(',') if item.strip()]


def load_settings():
    """The only place in the app that reads environment variables."""
    load_dotenv()

    secret_key = os.environ.get('SECRET_KEY')
    if not secret_key:
        secret_key = secrets.token_hex(32)
        logger.warning('SECRET_KEY not set: using a random key for this run (tokens reset on restart)')

    return {
        'SECRET_KEY': secret_key,
        'SQLALCHEMY_DATABASE_URI': os.environ.get('DATABASE_URL', 'sqlite:///tasks.db'),
        'SQLALCHEMY_TRACK_MODIFICATIONS': False,
        'DEBUG': _as_bool(os.environ.get('FLASK_DEBUG', 'false')),
        'HOST': os.environ.get('HOST', '127.0.0.1'),
        'PORT': int(os.environ.get('PORT', '5000')),
        'CORS_ORIGINS': _split_csv(os.environ.get('CORS_ORIGINS', DEFAULT_CORS_ORIGINS)),
        'TOKEN_MAX_AGE': int(os.environ.get('TOKEN_MAX_AGE', str(DEFAULT_TOKEN_MAX_AGE))),
        'LOG_LEVEL': os.environ.get('LOG_LEVEL', 'INFO').upper(),
    }

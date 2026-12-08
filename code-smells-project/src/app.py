"""Raiz de composição: monta a aplicação e conecta as dependências."""
import logging

from flask import Flask
from flask_cors import CORS

from src.config.settings import load_settings
from src.database.connection import init_db
from src.database.seed import make_seed
from src.database.session import close_db
from src.middlewares.error_handler import register_error_handlers
from src.services.token_service import TokenService
from src.views.routes import create_blueprint


def create_app(settings=None):
    settings = settings or load_settings()
    logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = Flask(__name__)
    app.config.from_object(settings)

    CORS(app, origins=settings.CORS_ORIGINS)
    app.extensions["token_service"] = TokenService(settings.SECRET_KEY, settings.TOKEN_MAX_AGE)

    init_db(settings.DB_PATH, make_seed(settings.SEED_ADMIN_PASSWORD))
    app.teardown_appcontext(close_db)

    app.register_blueprint(create_blueprint())
    register_error_handlers(app)
    return app

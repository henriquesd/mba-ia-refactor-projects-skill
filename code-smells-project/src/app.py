import logging

from flask import Flask
from flask_cors import CORS

from src.config.settings import Settings
from src.database import session
from src.middlewares.error_handler import register_error_handlers
from src.views.routes import bp

logger = logging.getLogger(__name__)


def create_app(settings=Settings):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = Flask(__name__)
    app.config.from_object(settings)
    if settings.SECRET_KEY_GENERATED:
        logger.warning("SECRET_KEY não definida: usando chave aleatória (tokens invalidam a cada reinício)")
    if not settings.ADMIN_TOKEN:
        logger.warning("ADMIN_TOKEN não definido: endpoints /admin/* desabilitados")

    CORS(app, origins=settings.CORS_ORIGINS.split(","))
    session.init_app(app)
    register_error_handlers(app)
    app.register_blueprint(bp)
    return app

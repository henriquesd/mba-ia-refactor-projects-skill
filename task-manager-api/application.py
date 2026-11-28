import logging

from flask import Flask
from flask_cors import CORS

import models  # noqa: F401  (registers the tables on db.metadata)
from config.settings import Settings
from database import db
from middlewares.error_handler import register_error_handlers
from routes import register_routes
from services.auth_service import TokenService
from services.notification_service import NotificationService

logger = logging.getLogger(__name__)


def create_app(settings=Settings):
    """Composition root: builds the app and wires config, DB, services, routes and middlewares."""
    logging.basicConfig(level=settings.LOG_LEVEL, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
    if not settings.SECRET_KEY_FROM_ENV:
        logger.warning('SECRET_KEY not set; using a random key for this run (tokens reset on restart)')

    app = Flask(__name__)
    app.config.from_object(settings)

    CORS(app, origins=settings.CORS_ORIGINS)
    db.init_app(app)

    app.extensions['token_service'] = TokenService(settings.SECRET_KEY, settings.TOKEN_MAX_AGE)
    app.extensions['notification_service'] = NotificationService(
        settings.SMTP_HOST, settings.SMTP_PORT, settings.SMTP_USER, settings.SMTP_PASSWORD, settings.SMTP_SENDER,
    )

    register_routes(app)
    register_error_handlers(app)

    with app.app_context():
        db.create_all()

    return app

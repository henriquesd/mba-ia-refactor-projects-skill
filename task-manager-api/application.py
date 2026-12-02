"""Composition root: builds the Flask app and wires config, DB, routes and middlewares."""
import logging

from flask import Flask
from flask_cors import CORS

import models  # noqa: F401 — registers the tables before create_all()
from config import Settings
from database import db
from middlewares.error_handler import register_error_handlers
from routes.category_routes import category_bp
from routes.report_routes import report_bp
from routes.system_routes import system_bp
from routes.task_routes import task_bp
from routes.user_routes import user_bp

logger = logging.getLogger(__name__)


def create_app(settings=Settings):
    logging.basicConfig(level=settings.LOG_LEVEL, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
    if settings.SECRET_KEY_GENERATED:
        logger.warning('SECRET_KEY not set — using a random key; tokens reset on every restart.')

    app = Flask(__name__)
    app.config.from_object(settings)

    CORS(app, origins=settings.CORS_ORIGINS)
    db.init_app(app)

    for blueprint in (system_bp, task_bp, user_bp, category_bp, report_bp):
        app.register_blueprint(blueprint)
    register_error_handlers(app)

    with app.app_context():
        db.create_all()

    return app

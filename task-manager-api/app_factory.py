"""Composition root: builds the Flask app and wires every dependency."""
import logging

from flask import Flask
from flask_cors import CORS

import models  # noqa: F401  registers every model before create_all()
from config.settings import load_settings
from database import db
from middlewares.error_handler import register_error_handlers
from routes.category_routes import category_bp
from routes.report_routes import report_bp
from routes.system_routes import system_bp
from routes.task_routes import task_bp
from routes.user_routes import user_bp
from services.token_service import TokenService


def create_app(overrides=None):
    settings = load_settings()
    if overrides:
        settings.update(overrides)
    logging.basicConfig(level=settings['LOG_LEVEL'], format='%(asctime)s %(levelname)s %(name)s: %(message)s')

    app = Flask(__name__)
    app.config.update(settings)

    CORS(app, origins=settings['CORS_ORIGINS'])
    db.init_app(app)
    app.extensions['token_service'] = TokenService(settings['SECRET_KEY'], settings['TOKEN_MAX_AGE'])

    for blueprint in (system_bp, task_bp, user_bp, report_bp, category_bp):
        app.register_blueprint(blueprint)
    register_error_handlers(app)

    with app.app_context():
        db.create_all()

    return app

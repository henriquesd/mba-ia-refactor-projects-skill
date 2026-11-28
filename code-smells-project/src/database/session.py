from flask import current_app, g

from src.database.connection import connect, init_db


def get_db():
    if "db" not in g:
        g.db = connect(current_app.config["DB_PATH"])
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_app(app):
    init_db(app.config["DB_PATH"])
    app.teardown_appcontext(close_db)

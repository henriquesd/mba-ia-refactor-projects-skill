"""Conexão por requisição, guardada em `flask.g` e fechada no teardown."""
from flask import current_app, g

from src.database.connection import connect


def get_db():
    if "db" not in g:
        g.db = connect(current_app.config["DB_PATH"])
    return g.db


def get_readonly_db():
    if "db_ro" not in g:
        g.db_ro = connect(current_app.config["DB_PATH"], read_only=True)
    return g.db_ro


def close_db(_exc=None):
    for chave in ("db", "db_ro"):
        conn = g.pop(chave, None)
        if conn is not None:
            conn.close()

import sqlite3

from src.database.connection import connect_read_only, transaction
from src.errors import ValidationError


def resetar(db):
    with transaction(db):
        db.execute("DELETE FROM itens_pedido")
        db.execute("DELETE FROM pedidos")
        db.execute("DELETE FROM produtos")
        db.execute("DELETE FROM usuarios")


def consulta_somente_leitura(db_path, sql):
    """Runs one SELECT on a read-only connection, so it can never change data."""
    if not sql.lstrip().upper().startswith("SELECT"):
        raise ValidationError("Apenas consultas SELECT são permitidas")
    conn = connect_read_only(db_path)
    try:
        return [dict(row) for row in conn.execute(sql).fetchall()]
    except (sqlite3.Error, sqlite3.Warning):
        raise ValidationError("Query inválida") from None
    finally:
        conn.close()

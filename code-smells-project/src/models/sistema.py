"""Consultas de saúde do sistema e operações administrativas."""
import sqlite3

from src.database.connection import transaction
from src.models.errors import ValidationError

TABELAS_RESET = ("itens_pedido", "pedidos", "produtos", "usuarios")


def contagens(db):
    row = db.execute("""
        SELECT (SELECT COUNT(*) FROM produtos WHERE ativo = 1) AS produtos,
               (SELECT COUNT(*) FROM usuarios) AS usuarios,
               (SELECT COUNT(*) FROM pedidos) AS pedidos
    """).fetchone()
    return {"produtos": row["produtos"], "usuarios": row["usuarios"], "pedidos": row["pedidos"]}


def resetar(db):
    with transaction(db) as cur:
        for tabela in TABELAS_RESET:
            cur.execute(f"DELETE FROM {tabela}")


def consulta_somente_leitura(conn_leitura, sql):
    """Executa um único SELECT numa conexão aberta em modo read-only."""
    if not isinstance(sql, str) or not sql.strip().upper().startswith("SELECT"):
        raise ValidationError("Apenas consultas SELECT são permitidas")
    try:
        return [dict(row) for row in conn_leitura.execute(sql).fetchall()]
    except sqlite3.Error as e:
        raise ValidationError("Query inválida: " + str(e)) from e

from src.database.connection import transaction
from src.errors import BusinessRuleError, NotFoundError

STATUS_PENDENTE = "pendente"
STATUS_APROVADO = "aprovado"
STATUS_CANCELADO = "cancelado"
STATUS_VALIDOS = (STATUS_PENDENTE, STATUS_APROVADO, "enviado", "entregue", STATUS_CANCELADO)

_SQL_PEDIDOS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
           pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
"""


def criar(db, usuario_id, itens):
    """Creates the order, its items and the stock decrement in one transaction."""
    with transaction(db):
        total = 0
        reservado = {}
        linhas = []
        for item in itens:
            produto_id, quantidade = item["produto_id"], item["quantidade"]
            produto = db.execute(
                "SELECT nome, preco, estoque FROM produtos WHERE id = ?", (produto_id,)
            ).fetchone()
            if produto is None:
                raise BusinessRuleError(f"Produto {produto_id} não encontrado")
            reservado[produto_id] = reservado.get(produto_id, 0) + quantidade
            if produto["estoque"] < reservado[produto_id]:
                raise BusinessRuleError(f"Estoque insuficiente para {produto['nome']}")
            total += produto["preco"] * quantidade
            linhas.append((produto_id, quantidade, produto["preco"]))

        cursor = db.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
            (usuario_id, STATUS_PENDENTE, total),
        )
        pedido_id = cursor.lastrowid
        db.executemany(
            "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
            [(pedido_id, produto_id, quantidade, preco) for produto_id, quantidade, preco in linhas],
        )
        db.executemany(
            "UPDATE produtos SET estoque = estoque - ? WHERE id = ?",
            [(quantidade, produto_id) for produto_id, quantidade, _ in linhas],
        )
    return {"pedido_id": pedido_id, "total": total}


def listar(db, usuario_id=None):
    sql, params = _SQL_PEDIDOS, ()
    if usuario_id is not None:
        sql += " WHERE p.usuario_id = ?"
        params = (usuario_id,)
    sql += " ORDER BY p.id, i.id"

    pedidos = {}
    for row in db.execute(sql, params):
        pedido = pedidos.get(row["id"])
        if pedido is None:
            pedido = pedidos[row["id"]] = {
                "id": row["id"],
                "usuario_id": row["usuario_id"],
                "status": row["status"],
                "total": row["total"],
                "criado_em": row["criado_em"],
                "itens": [],
            }
        if row["item_id"] is not None:
            pedido["itens"].append({
                "produto_id": row["produto_id"],
                "produto_nome": row["produto_nome"] or "Desconhecido",
                "quantidade": row["quantidade"],
                "preco_unitario": row["preco_unitario"],
            })
    return list(pedidos.values())


def atualizar_status(db, pedido_id, status):
    with transaction(db):
        cursor = db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (status, pedido_id))
    if cursor.rowcount == 0:
        raise NotFoundError("Pedido não encontrado")


def contar(db):
    return db.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]

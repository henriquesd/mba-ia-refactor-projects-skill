"""Pedido: criação atômica com baixa de estoque, listagem e status."""
from collections import Counter

from src.database.connection import transaction
from src.models.errors import BusinessRuleError, NotFoundError, ValidationError

STATUS_PENDENTE = "pendente"
STATUS_VALIDOS = ("pendente", "aprovado", "enviado", "entregue", "cancelado")
PRODUTO_DESCONHECIDO = "Desconhecido"


def _inteiro_positivo(valor):
    return isinstance(valor, int) and not isinstance(valor, bool) and valor > 0


def validar_itens(itens):
    if not isinstance(itens, list) or not itens:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    for item in itens:
        if not isinstance(item, dict) or not _inteiro_positivo(item.get("produto_id")):
            raise ValidationError("Cada item precisa de um produto_id válido")
        if not _inteiro_positivo(item.get("quantidade")):
            raise ValidationError("Quantidade deve ser um inteiro maior que zero")
    return [{"produto_id": i["produto_id"], "quantidade": i["quantidade"]} for i in itens]


def criar(db, usuario_id, itens):
    """Valida estoque e grava pedido, itens e baixa de estoque numa única transação."""
    quantidades = Counter()
    for item in itens:
        quantidades[item["produto_id"]] += item["quantidade"]

    with transaction(db) as cur:
        if cur.execute("SELECT 1 FROM usuarios WHERE id = ?", (usuario_id,)).fetchone() is None:
            raise BusinessRuleError("Usuário " + str(usuario_id) + " não encontrado")

        marcadores = ", ".join("?" * len(quantidades))
        produtos = {
            row["id"]: row
            for row in cur.execute(
                f"SELECT id, nome, preco, estoque FROM produtos WHERE ativo = 1 AND id IN ({marcadores})",
                list(quantidades),
            )
        }

        total = 0
        for item in itens:
            produto = produtos.get(item["produto_id"])
            if produto is None:
                raise BusinessRuleError("Produto " + str(item["produto_id"]) + " não encontrado")
            if produto["estoque"] < quantidades[produto["id"]]:
                raise BusinessRuleError("Estoque insuficiente para " + produto["nome"])
            total += produto["preco"] * item["quantidade"]

        cur.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
            (usuario_id, STATUS_PENDENTE, total),
        )
        pedido_id = cur.lastrowid
        cur.executemany(
            "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
            [(pedido_id, i["produto_id"], i["quantidade"], produtos[i["produto_id"]]["preco"]) for i in itens],
        )
        cur.executemany(
            "UPDATE produtos SET estoque = estoque - ? WHERE id = ?",
            [(qtd, produto_id) for produto_id, qtd in quantidades.items()],
        )

    return {"pedido_id": pedido_id, "total": total}


def listar(db, usuario_id=None):
    """Pedidos com seus itens em uma única consulta (sem N+1)."""
    sql = """
        SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
               i.produto_id, i.quantidade, i.preco_unitario, pr.nome AS produto_nome
        FROM pedidos p
        LEFT JOIN itens_pedido i ON i.pedido_id = p.id
        LEFT JOIN produtos pr ON pr.id = i.produto_id
    """
    params = ()
    if usuario_id is not None:
        sql += " WHERE p.usuario_id = ?"
        params = (usuario_id,)
    sql += " ORDER BY p.id, i.id"

    pedidos = {}
    for row in db.execute(sql, params):
        pedido = pedidos.setdefault(row["id"], {
            "id": row["id"],
            "usuario_id": row["usuario_id"],
            "status": row["status"],
            "total": row["total"],
            "criado_em": row["criado_em"],
            "itens": [],
        })
        if row["produto_id"] is not None:
            pedido["itens"].append({
                "produto_id": row["produto_id"],
                "produto_nome": row["produto_nome"] or PRODUTO_DESCONHECIDO,
                "quantidade": row["quantidade"],
                "preco_unitario": row["preco_unitario"],
            })
    return list(pedidos.values())


def atualizar_status(db, pedido_id, novo_status):
    if novo_status not in STATUS_VALIDOS:
        raise ValidationError("Status inválido")
    cur = db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))
    if cur.rowcount == 0:
        raise NotFoundError("Pedido não encontrado")

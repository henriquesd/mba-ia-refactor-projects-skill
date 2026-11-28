from src.database.connection import transaction
from src.errors import NotFoundError

CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")
CATEGORIA_PADRAO = "geral"
NOME_MIN, NOME_MAX = 2, 200

CAMPOS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")


def _to_dict(row):
    return {campo: row[campo] for campo in CAMPOS}


def listar(db):
    return [_to_dict(row) for row in db.execute("SELECT * FROM produtos")]


def buscar_por_id(db, produto_id):
    row = db.execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
    if row is None:
        raise NotFoundError("Produto não encontrado")
    return _to_dict(row)


def criar(db, dados):
    with transaction(db):
        cursor = db.execute(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            (dados["nome"], dados["descricao"], dados["preco"], dados["estoque"], dados["categoria"]),
        )
    return cursor.lastrowid


def atualizar(db, produto_id, dados):
    with transaction(db):
        cursor = db.execute(
            "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
            (dados["nome"], dados["descricao"], dados["preco"], dados["estoque"], dados["categoria"], produto_id),
        )
    if cursor.rowcount == 0:
        raise NotFoundError("Produto não encontrado")


def deletar(db, produto_id):
    # itens_pedido rows are kept on purpose: they are order history with their own price snapshot.
    with transaction(db):
        cursor = db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
    if cursor.rowcount == 0:
        raise NotFoundError("Produto não encontrado")


def buscar(db, termo="", categoria=None, preco_min=None, preco_max=None):
    clauses, params = ["1=1"], []
    if termo:
        clauses.append("(nome LIKE ? OR descricao LIKE ?)")
        params += [f"%{termo}%", f"%{termo}%"]
    if categoria:
        clauses.append("categoria = ?")
        params.append(categoria)
    if preco_min is not None:
        clauses.append("preco >= ?")
        params.append(preco_min)
    if preco_max is not None:
        clauses.append("preco <= ?")
        params.append(preco_max)
    sql = "SELECT * FROM produtos WHERE " + " AND ".join(clauses)
    return [_to_dict(row) for row in db.execute(sql, params)]


def contar(db):
    return db.execute("SELECT COUNT(*) FROM produtos").fetchone()[0]

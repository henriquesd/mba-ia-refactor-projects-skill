"""Produto: regras de domínio e acesso a dados."""
from src.models.errors import NotFoundError, ValidationError

CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")
CATEGORIA_PADRAO = "geral"
NOME_MIN = 2
NOME_MAX = 200
CAMPOS_PUBLICOS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")
_SELECT = "SELECT " + ", ".join(CAMPOS_PUBLICOS) + " FROM produtos"


def _to_dict(row):
    return {campo: row[campo] for campo in CAMPOS_PUBLICOS}


def _numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def validar(dados):
    """Valida o payload de criação/atualização e devolve os campos normalizados."""
    if not isinstance(dados, dict) or not dados:
        raise ValidationError("Dados inválidos")
    for campo, rotulo in (("nome", "Nome"), ("preco", "Preço"), ("estoque", "Estoque")):
        if campo not in dados:
            raise ValidationError(f"{rotulo} é obrigatório")

    nome = dados["nome"]
    descricao = dados.get("descricao", "")
    preco = dados["preco"]
    estoque = dados["estoque"]
    categoria = dados.get("categoria", CATEGORIA_PADRAO)

    if not isinstance(nome, str) or not isinstance(descricao, str) or not isinstance(categoria, str):
        raise ValidationError("Nome, descrição e categoria devem ser texto")
    if not _numero(preco):
        raise ValidationError("Preço deve ser numérico")
    if not isinstance(estoque, int) or isinstance(estoque, bool):
        raise ValidationError("Estoque deve ser um número inteiro")
    if preco < 0:
        raise ValidationError("Preço não pode ser negativo")
    if estoque < 0:
        raise ValidationError("Estoque não pode ser negativo")
    if len(nome) < NOME_MIN:
        raise ValidationError("Nome muito curto")
    if len(nome) > NOME_MAX:
        raise ValidationError("Nome muito longo")
    if categoria not in CATEGORIAS_VALIDAS:
        raise ValidationError("Categoria inválida. Válidas: " + str(list(CATEGORIAS_VALIDAS)))

    return {"nome": nome, "descricao": descricao, "preco": preco, "estoque": estoque, "categoria": categoria}


def listar(db):
    return [_to_dict(row) for row in db.execute(_SELECT + " WHERE ativo = 1 ORDER BY id")]


def obter(db, produto_id):
    row = db.execute(_SELECT + " WHERE id = ? AND ativo = 1", (produto_id,)).fetchone()
    if row is None:
        raise NotFoundError("Produto não encontrado")
    return _to_dict(row)


def criar(db, campos):
    cur = db.execute(
        "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
        (campos["nome"], campos["descricao"], campos["preco"], campos["estoque"], campos["categoria"]),
    )
    return cur.lastrowid


def atualizar(db, produto_id, campos):
    db.execute(
        "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ? AND ativo = 1",
        (campos["nome"], campos["descricao"], campos["preco"], campos["estoque"], campos["categoria"], produto_id),
    )


def desativar(db, produto_id):
    """Exclusão lógica: os itens de pedidos antigos continuam apontando para um produto válido."""
    db.execute("UPDATE produtos SET ativo = 0 WHERE id = ?", (produto_id,))


def buscar(db, termo="", categoria=None, preco_min=None, preco_max=None):
    clausulas, params = ["ativo = 1"], []
    if termo:
        clausulas.append("(nome LIKE ? OR descricao LIKE ?)")
        params += [f"%{termo}%", f"%{termo}%"]
    if categoria:
        clausulas.append("categoria = ?")
        params.append(categoria)
    if preco_min is not None:
        clausulas.append("preco >= ?")
        params.append(preco_min)
    if preco_max is not None:
        clausulas.append("preco <= ?")
        params.append(preco_max)
    sql = f"{_SELECT} WHERE {' AND '.join(clausulas)} ORDER BY id"
    return [_to_dict(row) for row in db.execute(sql, params)]

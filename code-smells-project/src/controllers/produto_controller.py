from flask import jsonify, request

from src.database.session import get_db
from src.models import produto as produto_model
from src.models.errors import ValidationError


def listar_produtos():
    return jsonify({"dados": produto_model.listar(get_db()), "sucesso": True}), 200


def buscar_produto(id):
    return jsonify({"dados": produto_model.obter(get_db(), id), "sucesso": True}), 200


def criar_produto():
    campos = produto_model.validar(request.get_json(silent=True))
    produto_id = produto_model.criar(get_db(), campos)
    return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201


def atualizar_produto(id):
    db = get_db()
    produto_model.obter(db, id)
    produto_model.atualizar(db, id, produto_model.validar(request.get_json(silent=True)))
    return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200


def deletar_produto(id):
    db = get_db()
    produto_model.obter(db, id)
    produto_model.desativar(db, id)
    return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200


def buscar_produtos():
    resultados = produto_model.buscar(
        get_db(),
        termo=request.args.get("q", ""),
        categoria=request.args.get("categoria") or None,
        preco_min=_preco_query("preco_min"),
        preco_max=_preco_query("preco_max"),
    )
    return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200


def _preco_query(nome):
    valor = request.args.get(nome)
    if not valor:
        return None
    try:
        return float(valor)
    except ValueError as e:
        raise ValidationError(f"{nome} deve ser numérico") from e

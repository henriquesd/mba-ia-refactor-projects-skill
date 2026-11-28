import logging

from flask import jsonify, request

from src.controllers import validators
from src.database.session import get_db
from src.models import produto

logger = logging.getLogger(__name__)


def listar_produtos():
    produtos = produto.listar(get_db())
    return jsonify({"dados": produtos, "sucesso": True}), 200


def buscar_produto(produto_id):
    return jsonify({"dados": produto.buscar_por_id(get_db(), produto_id), "sucesso": True}), 200


def buscar_produtos():
    filtros = validators.validar_filtros_busca(request.args)
    resultados = produto.buscar(get_db(), **filtros)
    return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200


def criar_produto():
    dados = validators.validar_produto(request.get_json(silent=True))
    produto_id = produto.criar(get_db(), dados)
    logger.info("Produto criado com ID %s", produto_id)
    return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201


def atualizar_produto(produto_id):
    db = get_db()
    produto.buscar_por_id(db, produto_id)
    dados = validators.validar_produto(request.get_json(silent=True))
    produto.atualizar(db, produto_id, dados)
    return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200


def deletar_produto(produto_id):
    produto.deletar(get_db(), produto_id)
    logger.info("Produto %s deletado", produto_id)
    return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200

from flask import jsonify, request

from src.controllers import validators
from src.database.session import get_db
from src.models import pedido
from src.services import notification_service


def criar_pedido():
    usuario_id, itens = validators.validar_pedido(request.get_json(silent=True))
    resultado = pedido.criar(get_db(), usuario_id, itens)
    notification_service.pedido_criado(resultado["pedido_id"], usuario_id)
    return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201


def listar_todos_pedidos():
    return jsonify({"dados": pedido.listar(get_db()), "sucesso": True}), 200


def listar_pedidos_usuario(usuario_id):
    return jsonify({"dados": pedido.listar(get_db(), usuario_id), "sucesso": True}), 200


def atualizar_status_pedido(pedido_id):
    novo_status = validators.validar_status(request.get_json(silent=True))
    pedido.atualizar_status(get_db(), pedido_id, novo_status)
    notification_service.status_alterado(pedido_id, novo_status)
    return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200

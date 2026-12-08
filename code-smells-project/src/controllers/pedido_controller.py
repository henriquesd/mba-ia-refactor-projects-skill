from flask import jsonify, request

from src.database.session import get_db
from src.models import pedido as pedido_model
from src.models.errors import ValidationError
from src.services import notification_service


def criar_pedido():
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict) or not dados:
        raise ValidationError("Dados inválidos")
    usuario_id = dados.get("usuario_id")
    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    if not isinstance(usuario_id, int) or isinstance(usuario_id, bool):
        raise ValidationError("Usuario ID deve ser um número inteiro")
    itens = pedido_model.validar_itens(dados.get("itens"))

    resultado = pedido_model.criar(get_db(), usuario_id, itens)
    notification_service.pedido_criado(resultado["pedido_id"], usuario_id)
    return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201


def listar_pedidos_usuario(usuario_id):
    return jsonify({"dados": pedido_model.listar(get_db(), usuario_id), "sucesso": True}), 200


def listar_todos_pedidos():
    return jsonify({"dados": pedido_model.listar(get_db()), "sucesso": True}), 200


def atualizar_status_pedido(pedido_id):
    dados = request.get_json(silent=True)
    novo_status = dados.get("status", "") if isinstance(dados, dict) else ""
    pedido_model.atualizar_status(get_db(), pedido_id, novo_status)
    notification_service.status_alterado(pedido_id, novo_status)
    return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200

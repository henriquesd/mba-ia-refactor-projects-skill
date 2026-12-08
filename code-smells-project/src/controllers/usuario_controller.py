import logging

from flask import current_app, jsonify, request

from src.database.session import get_db
from src.models import usuario as usuario_model
from src.models.errors import ValidationError

logger = logging.getLogger(__name__)


def listar_usuarios():
    return jsonify({"dados": usuario_model.listar(get_db()), "sucesso": True}), 200


def buscar_usuario(id):
    return jsonify({"dados": usuario_model.obter(get_db(), id), "sucesso": True}), 200


def criar_usuario():
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict) or not dados:
        raise ValidationError("Dados inválidos")
    usuario_id = usuario_model.criar(get_db(), dados.get("nome", ""), dados.get("email", ""), dados.get("senha", ""))
    logger.info("Usuário criado: id=%s", usuario_id)
    return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201


def login():
    dados = request.get_json(silent=True)
    dados = dados if isinstance(dados, dict) else {}
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not isinstance(email, str) or not isinstance(senha, str) or not email or not senha:
        raise ValidationError("Email e senha são obrigatórios")

    usuario = usuario_model.autenticar(get_db(), email, senha)
    if usuario is None:
        logger.info("Falha de login")
        return jsonify({"erro": "Email ou senha inválidos", "sucesso": False}), 401

    token = current_app.extensions["token_service"].emitir(usuario["id"])
    logger.info("Login bem-sucedido: id=%s", usuario["id"])
    return jsonify({"dados": usuario, "token": token, "sucesso": True, "mensagem": "Login OK"}), 200

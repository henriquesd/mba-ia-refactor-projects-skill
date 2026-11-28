import logging

from flask import current_app, jsonify, request

from src.controllers import validators
from src.database.session import get_db
from src.errors import UnauthorizedError
from src.models import usuario
from src.services import token_service

logger = logging.getLogger(__name__)


def listar_usuarios():
    return jsonify({"dados": usuario.listar(get_db()), "sucesso": True}), 200


def buscar_usuario(usuario_id):
    return jsonify({"dados": usuario.buscar_por_id(get_db(), usuario_id), "sucesso": True}), 200


def criar_usuario():
    nome, email, senha = validators.validar_usuario(request.get_json(silent=True))
    usuario_id = usuario.criar(get_db(), nome, email, senha)
    logger.info("Usuário criado com ID %s", usuario_id)
    return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201


def login():
    email, senha = validators.validar_login(request.get_json(silent=True))
    dados_usuario = usuario.autenticar(get_db(), email, senha)
    if dados_usuario is None:
        logger.info("Login falhou")
        raise UnauthorizedError("Email ou senha inválidos")

    token = token_service.gerar_token(current_app.config["SECRET_KEY"], dados_usuario)
    logger.info("Login bem-sucedido para o usuário %s", dados_usuario["id"])
    return jsonify({"dados": dados_usuario, "token": token, "sucesso": True, "mensagem": "Login OK"}), 200

"""Tradução central de erros em respostas JSON."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from src.models.errors import (
    AppError,
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationError,
)

logger = logging.getLogger(__name__)

STATUS_POR_ERRO = (
    (ValidationError, 400),
    (BusinessRuleError, 400),
    (UnauthorizedError, 401),
    (ForbiddenError, 403),
    (NotFoundError, 404),
    (ConflictError, 409),
)


def _status_de(erro):
    return next((status for tipo, status in STATUS_POR_ERRO if isinstance(erro, tipo)), 500)


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(erro):
        return jsonify({"erro": erro.message, "sucesso": False}), _status_de(erro)

    @app.errorhandler(HTTPException)
    def handle_http_error(erro):
        return jsonify({"erro": erro.description, "sucesso": False}), erro.code

    @app.errorhandler(Exception)
    def handle_unexpected(_erro):
        logger.exception("Erro não tratado")
        return jsonify({"erro": "Erro interno do servidor", "sucesso": False}), 500

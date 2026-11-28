import logging

from flask import current_app, jsonify, request

from src.database.session import get_db
from src.errors import ValidationError
from src.models import admin

logger = logging.getLogger(__name__)


def reset_database():
    admin.resetar(get_db())
    logger.warning("Banco de dados resetado via /admin/reset-db")
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200


def executar_query():
    dados = request.get_json(silent=True)
    query = dados.get("sql", "") if isinstance(dados, dict) else ""
    if not query or not isinstance(query, str):
        raise ValidationError("Query não informada")
    linhas = admin.consulta_somente_leitura(current_app.config["DB_PATH"], query)
    return jsonify({"dados": linhas, "sucesso": True}), 200

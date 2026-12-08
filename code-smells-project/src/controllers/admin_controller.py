import logging

from flask import jsonify, request

from src.database.session import get_db, get_readonly_db
from src.models import sistema as sistema_model
from src.models.errors import ValidationError

logger = logging.getLogger(__name__)


def reset_database():
    sistema_model.resetar(get_db())
    logger.warning("Banco de dados resetado por um administrador")
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200


def executar_query():
    dados = request.get_json(silent=True)
    sql = dados.get("sql", "") if isinstance(dados, dict) else ""
    if not sql:
        raise ValidationError("Query não informada")
    resultado = sistema_model.consulta_somente_leitura(get_readonly_db(), sql)
    return jsonify({"dados": resultado, "sucesso": True}), 200

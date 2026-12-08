from flask import jsonify

from src.database.session import get_db
from src.models import relatorio as relatorio_model


def relatorio_vendas():
    return jsonify({"dados": relatorio_model.vendas(get_db()), "sucesso": True}), 200

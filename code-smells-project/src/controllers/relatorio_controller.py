from flask import jsonify

from src.database.session import get_db
from src.models import relatorio


def relatorio_vendas():
    return jsonify({"dados": relatorio.vendas(get_db()), "sucesso": True}), 200

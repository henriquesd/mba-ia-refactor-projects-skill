from flask import current_app, jsonify

from src.database.session import get_db
from src.models import pedido, produto, usuario


def index():
    return jsonify({
        "mensagem": "Bem-vindo à API da Loja",
        "versao": current_app.config["VERSION"],
        "endpoints": {
            "produtos": "/produtos",
            "usuarios": "/usuarios",
            "pedidos": "/pedidos",
            "login": "/login",
            "relatorios": "/relatorios/vendas",
            "health": "/health",
        },
    })


def health_check():
    db = get_db()
    return jsonify({
        "status": "ok",
        "database": "connected",
        "counts": {
            "produtos": produto.contar(db),
            "usuarios": usuario.contar(db),
            "pedidos": pedido.contar(db),
        },
        "versao": current_app.config["VERSION"],
        "ambiente": current_app.config["APP_ENV"],
    }), 200

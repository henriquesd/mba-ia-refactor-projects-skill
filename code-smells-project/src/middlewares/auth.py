"""Autenticação por token Bearer e guarda de rotas administrativas."""
from functools import wraps

from flask import current_app, request

from src.database.session import get_db
from src.models import usuario as usuario_model
from src.models.errors import ForbiddenError, UnauthorizedError

_PREFIXO = "Bearer "


def usuario_atual():
    cabecalho = request.headers.get("Authorization", "")
    if not cabecalho.startswith(_PREFIXO):
        return None
    usuario_id = current_app.extensions["token_service"].ler(cabecalho[len(_PREFIXO):].strip())
    if usuario_id is None:
        return None
    return usuario_model.buscar_por_id(get_db(), usuario_id)


def require_auth():
    usuario = usuario_atual()
    if usuario is None:
        raise UnauthorizedError("Token inválido ou ausente")
    return usuario


def require_admin(fn):
    """Protege a rota inteira: 401 sem token válido, 403 se não for admin."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not usuario_model.is_admin(require_auth()):
            raise ForbiddenError("Acesso restrito a administradores")
        return fn(*args, **kwargs)
    return wrapper

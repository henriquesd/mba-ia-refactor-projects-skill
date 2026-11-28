import hmac
from functools import wraps

from flask import current_app, request

from src.errors import ForbiddenError


def require_admin(view):
    """Allows the request only with header X-Admin-Token equal to ADMIN_TOKEN (disabled if unset)."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        esperado = current_app.config["ADMIN_TOKEN"]
        recebido = request.headers.get("X-Admin-Token", "")
        if not esperado or not hmac.compare_digest(recebido.encode(), esperado.encode()):
            raise ForbiddenError("Acesso restrito a administradores")
        return view(*args, **kwargs)
    return wrapper

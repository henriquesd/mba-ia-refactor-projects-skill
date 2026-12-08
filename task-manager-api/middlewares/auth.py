from flask import current_app, request

from database import db
from models.user import User
from utils.errors import ForbiddenError, UnauthorizedError

BEARER_PREFIX = 'Bearer '


def token_service():
    return current_app.extensions['token_service']


def current_user():
    """The active user behind the request's bearer token, or None."""
    header = request.headers.get('Authorization', '')
    if not header.startswith(BEARER_PREFIX):
        return None
    user_id = token_service().verify(header[len(BEARER_PREFIX):].strip())
    if user_id is None:
        return None
    user = db.session.get(User, user_id)
    return user if user is not None and user.active else None


def require_auth():
    user = current_user()
    if user is None:
        raise UnauthorizedError('Token inválido ou ausente')
    return user


def require_admin():
    user = require_auth()
    if not user.is_admin():
        raise ForbiddenError('Acesso restrito a administradores')
    return user


def require_self_or_admin(target_user_id):
    user = require_auth()
    if user.id != target_user_id and not user.is_admin():
        raise ForbiddenError('Acesso negado')
    return user

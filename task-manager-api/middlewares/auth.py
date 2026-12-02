from flask import request

from models.user import User
from services.auth_service import read_user_id
from utils.errors import ForbiddenError, UnauthorizedError


def current_user():
    """The active user behind the `Authorization: Bearer <token>` header, or None."""
    scheme, _, token = request.headers.get('Authorization', '').partition(' ')
    if scheme.lower() != 'bearer' or not token:
        return None
    user_id = read_user_id(token.strip())
    user = User.find(user_id) if user_id is not None else None
    return user if user and user.active else None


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

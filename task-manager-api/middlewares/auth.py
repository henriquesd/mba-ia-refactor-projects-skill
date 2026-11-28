from flask import current_app, request

from models.user import User
from utils.errors import ForbiddenError, UnauthorizedError


def current_user():
    """The active user behind the request's `Authorization: Bearer <token>`, or None."""
    scheme, _, token = request.headers.get('Authorization', '').partition(' ')
    if scheme.lower() != 'bearer' or not token:
        return None
    user_id = current_app.extensions['token_service'].verify(token)
    user = User.find(user_id) if user_id else None
    return user if user and user.active else None


def require_admin():
    user = current_user()
    if user is None:
        raise UnauthorizedError('Token inválido ou ausente')
    if not user.is_admin():
        raise ForbiddenError('Acesso restrito a administradores')
    return user

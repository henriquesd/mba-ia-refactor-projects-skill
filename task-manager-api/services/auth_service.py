"""Signed, expiring auth tokens (itsdangerous ships with Flask)."""
from flask import current_app
from itsdangerous import BadSignature, URLSafeTimedSerializer

TOKEN_SALT = 'auth-token'


def _serializer():
    return URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt=TOKEN_SALT)


def issue_token(user):
    return _serializer().dumps({'uid': user.id})


def read_user_id(token):
    """Return the user id inside a valid token, or None if it is forged or expired."""
    try:
        payload = _serializer().loads(token, max_age=current_app.config['TOKEN_MAX_AGE_SECONDS'])
    except BadSignature:
        return None
    return payload.get('uid') if isinstance(payload, dict) else None

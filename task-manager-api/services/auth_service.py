from itsdangerous import BadSignature, URLSafeTimedSerializer


class TokenService:
    """Issues and verifies signed, expiring login tokens."""

    def __init__(self, secret_key, max_age):
        self._serializer = URLSafeTimedSerializer(secret_key, salt='auth-token')
        self._max_age = max_age

    def issue(self, user_id):
        return self._serializer.dumps({'uid': user_id})

    def verify(self, token):
        """Return the user id inside a valid token, or None (bad signature or expired)."""
        try:
            data = self._serializer.loads(token, max_age=self._max_age)
        except BadSignature:
            return None
        return data.get('uid') if isinstance(data, dict) else None

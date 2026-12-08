"""Tokens de acesso assinados e com expiração (itsdangerous, dependência do Flask)."""
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

_SALT = "auth-token"


class TokenService:
    def __init__(self, secret_key, max_age):
        self._serializer = URLSafeTimedSerializer(secret_key, salt=_SALT)
        self._max_age = max_age

    def emitir(self, usuario_id):
        return self._serializer.dumps({"uid": usuario_id})

    def ler(self, token):
        """Devolve o id do usuário, ou None se o token for inválido ou expirado."""
        try:
            dados = self._serializer.loads(token, max_age=self._max_age)
        except (BadSignature, SignatureExpired):
            return None
        uid = dados.get("uid") if isinstance(dados, dict) else None
        return uid if isinstance(uid, int) else None

from itsdangerous import URLSafeTimedSerializer

SALT = "auth"


def gerar_token(secret_key, usuario):
    """Signed, timestamped token. Verify with URLSafeTimedSerializer.loads(..., max_age=...)."""
    return URLSafeTimedSerializer(secret_key, salt=SALT).dumps({"uid": usuario["id"], "tipo": usuario["tipo"]})

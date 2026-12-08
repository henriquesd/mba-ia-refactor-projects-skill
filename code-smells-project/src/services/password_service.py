"""Hash de senhas com KDF lento e salgado (werkzeug, já incluso no Flask)."""
from werkzeug.security import check_password_hash, generate_password_hash

_HASH_PREFIXES = ("scrypt:", "pbkdf2:")


def hash_password(senha):
    return generate_password_hash(senha)


def verify_password(senha_hash, senha):
    return bool(senha_hash) and is_hashed(senha_hash) and check_password_hash(senha_hash, senha)


def is_hashed(valor):
    return isinstance(valor, str) and valor.startswith(_HASH_PREFIXES)

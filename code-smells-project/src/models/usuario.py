from werkzeug.security import check_password_hash, generate_password_hash

from src.database.connection import transaction
from src.errors import NotFoundError

TIPO_PADRAO = "cliente"

# Allow-list: the password hash never leaves this module.
CAMPOS_PUBLICOS = ("id", "nome", "email", "tipo", "criado_em")
CAMPOS_LOGIN = ("id", "nome", "email", "tipo")


def _to_dict(row, campos=CAMPOS_PUBLICOS):
    return {campo: row[campo] for campo in campos}


def listar(db):
    return [_to_dict(row) for row in db.execute("SELECT * FROM usuarios")]


def buscar_por_id(db, usuario_id):
    row = db.execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
    if row is None:
        raise NotFoundError("Usuário não encontrado")
    return _to_dict(row)


def criar(db, nome, email, senha, tipo=TIPO_PADRAO):
    with transaction(db):
        cursor = db.execute(
            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            (nome, email, generate_password_hash(senha), tipo),
        )
    return cursor.lastrowid


def autenticar(db, email, senha):
    for row in db.execute("SELECT * FROM usuarios WHERE email = ?", (email,)):
        if check_password_hash(row["senha"], senha):
            return _to_dict(row, CAMPOS_LOGIN)
    return None


def contar(db):
    return db.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]

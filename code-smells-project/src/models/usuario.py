"""Usuário: cadastro, autenticação e serialização sem dados sensíveis."""
import re

from src.models.errors import ConflictError, NotFoundError, ValidationError
from src.services.password_service import hash_password, verify_password

TIPO_CLIENTE = "cliente"
TIPO_ADMIN = "admin"
CAMPOS_PUBLICOS = ("id", "nome", "email", "tipo", "criado_em")
CAMPOS_LOGIN = ("id", "nome", "email", "tipo")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_SELECT = "SELECT " + ", ".join(CAMPOS_PUBLICOS) + " FROM usuarios"


def _to_dict(row, campos=CAMPOS_PUBLICOS):
    return {campo: row[campo] for campo in campos}


def listar(db):
    return [_to_dict(row) for row in db.execute(_SELECT + " ORDER BY id")]


def buscar_por_id(db, usuario_id):
    row = db.execute(_SELECT + " WHERE id = ?", (usuario_id,)).fetchone()
    return _to_dict(row) if row else None


def obter(db, usuario_id):
    usuario = buscar_por_id(db, usuario_id)
    if usuario is None:
        raise NotFoundError("Usuário não encontrado")
    return usuario


def criar(db, nome, email, senha):
    """Cadastro público: o tipo é sempre `cliente`."""
    if not all(isinstance(v, str) and v for v in (nome, email, senha)):
        raise ValidationError("Nome, email e senha são obrigatórios")
    if not _EMAIL_RE.match(email):
        raise ValidationError("Email inválido")
    if db.execute("SELECT 1 FROM usuarios WHERE email = ?", (email,)).fetchone():
        raise ConflictError("Email já cadastrado")
    cur = db.execute(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        (nome, email, hash_password(senha), TIPO_CLIENTE),
    )
    return cur.lastrowid


def autenticar(db, email, senha):
    row = db.execute(
        "SELECT id, nome, email, tipo, senha FROM usuarios WHERE email = ?", (email,)
    ).fetchone()
    if row is None or not verify_password(row["senha"], senha):
        return None
    return _to_dict(row, CAMPOS_LOGIN)


def is_admin(usuario):
    return usuario is not None and usuario["tipo"] == TIPO_ADMIN

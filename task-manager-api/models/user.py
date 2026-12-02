import re

from sqlalchemy import func
from werkzeug.security import check_password_hash, generate_password_hash

from database import db, transaction
from models.task import Task
from utils.dates import utcnow
from utils.errors import ConflictError, NotFoundError, ValidationError

ROLES = ('user', 'admin', 'manager')
DEFAULT_ROLE = 'user'
ADMIN_ROLE = 'admin'
ADMIN_ONLY_FIELDS = ('role', 'active')
MIN_PASSWORD_LENGTH = 4
EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$')


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        """Public representation. The password hash never leaves the model."""
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password, password)

    def is_admin(self):
        return self.role == ADMIN_ROLE

    # --- validation -------------------------------------------------------

    @staticmethod
    def validate_name(name):
        if not isinstance(name, str) or not name.strip():
            raise ValidationError('Nome é obrigatório')

    @staticmethod
    def validate_email(email):
        if not isinstance(email, str) or not EMAIL_PATTERN.match(email):
            raise ValidationError('Email inválido')

    @staticmethod
    def validate_password(password, message):
        if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
            raise ValidationError(message)

    @staticmethod
    def validate_role(role):
        if role not in ROLES:
            raise ValidationError('Role inválido')

    @classmethod
    def ensure_email_available(cls, email, user_id=None):
        existing = cls.find_by_email(email)
        if existing and existing.id != user_id:
            raise ConflictError('Email já cadastrado')

    @classmethod
    def clean_update(cls, data, user_id):
        if 'name' in data:
            cls.validate_name(data['name'])
        if 'email' in data:
            cls.validate_email(data['email'])
            cls.ensure_email_available(data['email'], user_id)
        if 'password' in data:
            cls.validate_password(data['password'], 'Senha muito curta')
        if 'role' in data:
            cls.validate_role(data['role'])
        if 'active' in data and not isinstance(data['active'], bool):
            raise ValidationError('active deve ser booleano')
        return {key: data[key] for key in ('name', 'email', 'password', 'role', 'active') if key in data}

    # --- queries ----------------------------------------------------------

    @classmethod
    def find(cls, user_id):
        return db.session.get(cls, user_id)

    @classmethod
    def find_or_fail(cls, user_id):
        user = cls.find(user_id)
        if user is None:
            raise NotFoundError('Usuário não encontrado')
        return user

    @classmethod
    def find_by_email(cls, email):
        return db.session.scalars(db.select(cls).filter_by(email=email)).first()

    @classmethod
    def all(cls):
        return db.session.scalars(db.select(cls)).all()

    @classmethod
    def count(cls):
        return db.session.scalar(db.select(func.count(cls.id)))

    # --- writes -----------------------------------------------------------

    @classmethod
    def create(cls, name, email, password, role=DEFAULT_ROLE):
        user = cls(name=name, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return user

    def update(self, fields):
        for key, value in fields.items():
            if key == 'password':
                self.set_password(value)
            else:
                setattr(self, key, value)
        db.session.commit()
        return self

    def delete_with_tasks(self):
        with transaction() as session:
            session.execute(db.delete(Task).where(Task.user_id == self.id))
            session.delete(self)

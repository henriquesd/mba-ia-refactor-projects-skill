import re

from sqlalchemy import select
from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from utils.dates import utcnow
from utils.errors import ConflictError, NotFoundError

ROLES = ('user', 'admin', 'manager')
DEFAULT_ROLE = 'user'
ADMIN_ROLE = 'admin'
MIN_PASSWORD_LENGTH = 4
EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$')
PUBLIC_FIELDS = ('id', 'name', 'email', 'role', 'active')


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
        """Allow-list serialization: the password hash never leaves the model."""
        data = {field: getattr(self, field) for field in PUBLIC_FIELDS}
        data['created_at'] = str(self.created_at)
        return data

    def set_password(self, plain_password):
        self.password = generate_password_hash(plain_password)

    def check_password(self, plain_password):
        return check_password_hash(self.password, plain_password)

    def is_admin(self):
        return self.role == ADMIN_ROLE

    @staticmethod
    def is_valid_email(email):
        return isinstance(email, str) and bool(EMAIL_PATTERN.match(email))

    @classmethod
    def get_or_404(cls, user_id):
        user = db.session.get(cls, user_id)
        if user is None:
            raise NotFoundError('Usuário não encontrado')
        return user

    @classmethod
    def find_by_email(cls, email):
        return db.session.scalar(select(cls).where(cls.email == email))

    @classmethod
    def ensure_email_free(cls, email, own_id=None):
        existing = cls.find_by_email(email)
        if existing and existing.id != own_id:
            raise ConflictError('Email já cadastrado')

    @classmethod
    def list_all(cls):
        return db.session.scalars(select(cls)).all()

    @classmethod
    def create(cls, name, email, password, role=DEFAULT_ROLE):
        cls.ensure_email_free(email)
        user = cls(name=name, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return user

    def update(self, fields):
        if 'email' in fields:
            User.ensure_email_free(fields['email'], own_id=self.id)
        password = fields.pop('password', None)
        if password is not None:
            self.set_password(password)
        for name, value in fields.items():
            setattr(self, name, value)
        db.session.commit()
        return self

    def delete(self):
        """Deletes the user and their tasks in one transaction."""
        from models.task import Task

        Task.delete_for_user(self.id)
        db.session.delete(self)
        db.session.commit()

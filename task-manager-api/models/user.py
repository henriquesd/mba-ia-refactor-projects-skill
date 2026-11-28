import re

from werkzeug.security import check_password_hash, generate_password_hash

from database import CrudMixin, db, transaction
from utils.dates import utcnow
from utils.errors import ConflictError, ValidationError

VALID_ROLES = ('user', 'admin', 'manager')
DEFAULT_ROLE = 'user'
ADMIN_ROLE = 'admin'
MIN_PASSWORD_LENGTH = 4
EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$')


class User(CrudMixin, db.Model):
    __tablename__ = 'users'
    NOT_FOUND_MESSAGE = 'Usuário não encontrado'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        # Allow-list: the password hash never leaves the model.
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

    @classmethod
    def find_by_email(cls, email):
        return db.session.scalars(db.select(cls).where(cls.email == email)).first()

    @classmethod
    def clean_create(cls, data):
        name = data.get('name')
        email = data.get('email')
        password = data.get('password')
        role = data.get('role', DEFAULT_ROLE)

        if not name:
            raise ValidationError('Nome é obrigatório')
        if not email:
            raise ValidationError('Email é obrigatório')
        if not password:
            raise ValidationError('Senha é obrigatória')
        _check_email_format(email)
        _check_password(password, 'Senha deve ter no mínimo 4 caracteres')
        _check_email_free(email)
        _check_role(role)
        return {'name': name, 'email': email, 'password': password, 'role': role}

    @classmethod
    def clean_update(cls, data, user):
        fields = {}
        if 'name' in data:
            if not isinstance(data['name'], str) or not data['name'].strip():
                raise ValidationError('Nome é obrigatório')
            fields['name'] = data['name']
        if 'email' in data:
            _check_email_format(data['email'])
            _check_email_free(data['email'], exclude_id=user.id)
            fields['email'] = data['email']
        if 'password' in data:
            _check_password(data['password'], 'Senha muito curta')
            fields['password'] = data['password']
        if 'role' in data:
            _check_role(data['role'])
            fields['role'] = data['role']
        if 'active' in data:
            if not isinstance(data['active'], bool):
                raise ValidationError('Campo active inválido')
            fields['active'] = data['active']
        return fields

    @classmethod
    def create(cls, fields):
        user = cls(name=fields['name'], email=fields['email'], role=fields['role'])
        user.set_password(fields['password'])
        return user.save()

    def update(self, fields):
        fields = dict(fields)
        password = fields.pop('password', None)
        for key, value in fields.items():
            setattr(self, key, value)
        if password is not None:
            self.set_password(password)
        return self.save()

    def delete_with_tasks(self):
        with transaction() as session:
            for task in self.tasks:
                session.delete(task)
            session.delete(self)


def _check_email_format(email):
    if not isinstance(email, str) or not EMAIL_PATTERN.match(email):
        raise ValidationError('Email inválido')


def _check_email_free(email, exclude_id=None):
    existing = User.find_by_email(email)
    if existing and existing.id != exclude_id:
        raise ConflictError('Email já cadastrado')


def _check_password(password, message):
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(message)


def _check_role(role):
    if role not in VALID_ROLES:
        raise ValidationError('Role inválido')

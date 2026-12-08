import logging

from flask import jsonify

from controllers.common import json_body
from middlewares.auth import require_admin, require_self_or_admin, token_service
from models.task import Task
from models.user import DEFAULT_ROLE, MIN_PASSWORD_LENGTH, ROLES, User
from utils.dates import utcnow
from utils.errors import ForbiddenError, UnauthorizedError, ValidationError

logger = logging.getLogger(__name__)

ADMIN_ONLY_FIELDS = ('role', 'active')


def _clean_email(email):
    if not User.is_valid_email(email):
        raise ValidationError('Email inválido')
    return email


def _clean_role(role):
    if role not in ROLES:
        raise ValidationError('Role inválido')
    return role


def _update_fields(data):
    fields = {}
    if 'name' in data:
        if not data['name'] or not isinstance(data['name'], str):
            raise ValidationError('Nome é obrigatório')
        fields['name'] = data['name']
    if 'email' in data:
        fields['email'] = _clean_email(data['email'])
    if 'password' in data:
        if not isinstance(data['password'], str) or len(data['password']) < MIN_PASSWORD_LENGTH:
            raise ValidationError('Senha muito curta')
        fields['password'] = data['password']
    if 'role' in data:
        fields['role'] = _clean_role(data['role'])
    if 'active' in data:
        if not isinstance(data['active'], bool):
            raise ValidationError('Active deve ser booleano')
        fields['active'] = data['active']
    return fields


def list_users():
    task_counts = Task.count_by(Task.user_id)
    result = []
    for user in User.list_all():
        data = user.to_dict()
        data['task_count'] = task_counts.get(user.id, 0)
        result.append(data)
    return jsonify(result), 200


def get_user(user_id):
    user = User.get_or_404(user_id)
    data = user.to_dict()
    data['tasks'] = [task.to_dict() for task in Task.list_for_user(user_id)]
    return jsonify(data), 200


def create_user():
    data = json_body()
    name, email, password = data.get('name'), data.get('email'), data.get('password')
    role = data.get('role', DEFAULT_ROLE)

    if not name:
        raise ValidationError('Nome é obrigatório')
    if not email:
        raise ValidationError('Email é obrigatório')
    if not password:
        raise ValidationError('Senha é obrigatória')
    _clean_email(email)
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(f'Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres')
    _clean_role(role)
    if role != DEFAULT_ROLE:
        require_admin()

    user = User.create(name=name, email=email, password=password, role=role)
    logger.info('User created: %s', user.id)
    return jsonify(user.to_dict()), 201


def update_user(user_id):
    actor = require_self_or_admin(user_id)
    user = User.get_or_404(user_id)
    fields = _update_fields(json_body())
    if not actor.is_admin() and any(field in fields for field in ADMIN_ONLY_FIELDS):
        raise ForbiddenError('Acesso restrito a administradores')
    user.update(fields)
    logger.info('User updated: %s by %s', user.id, actor.id)
    return jsonify(user.to_dict()), 200


def delete_user(user_id):
    actor = require_self_or_admin(user_id)
    User.get_or_404(user_id).delete()
    logger.info('User deleted: %s by %s', user_id, actor.id)
    return jsonify({'message': 'Usuário deletado com sucesso'}), 200


def get_user_tasks(user_id):
    User.get_or_404(user_id)
    now = utcnow()
    return jsonify([task.to_summary_dict(now) for task in Task.list_for_user(user_id)]), 200


def login():
    data = json_body()
    email, password = data.get('email'), data.get('password')
    if not email or not password:
        raise ValidationError('Email e senha são obrigatórios')

    user = User.find_by_email(email)
    if user is None or not isinstance(password, str) or not user.check_password(password):
        raise UnauthorizedError('Credenciais inválidas')
    if not user.active:
        raise ForbiddenError('Usuário inativo')

    return jsonify({
        'message': 'Login realizado com sucesso',
        'user': user.to_dict(),
        'token': token_service().issue(user.id),
    }), 200

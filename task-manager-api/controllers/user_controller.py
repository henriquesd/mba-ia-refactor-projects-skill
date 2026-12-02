import logging

from flask import jsonify

from controllers import json_body
from middlewares.auth import require_admin, require_self_or_admin
from models.task import Task
from models.user import ADMIN_ONLY_FIELDS, DEFAULT_ROLE, User
from services.auth_service import issue_token
from utils.dates import utcnow
from utils.errors import ForbiddenError, UnauthorizedError, ValidationError

logger = logging.getLogger(__name__)


def list_users():
    totals = Task.totals_by_user()
    result = [user.to_dict() | {'task_count': totals.get(user.id, (0, 0))[0]} for user in User.all()]
    return jsonify(result), 200


def get_user(user_id):
    user = User.find_or_fail(user_id)
    data = user.to_dict() | {'tasks': [task.to_dict() for task in Task.for_user(user_id)]}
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
    User.validate_name(name)
    User.validate_email(email)
    User.validate_password(password, 'Senha deve ter no mínimo 4 caracteres')
    User.ensure_email_available(email)
    User.validate_role(role)
    if role != DEFAULT_ROLE:
        require_admin()  # public sign-up may only create plain users

    user = User.create(name, email, password, role)
    logger.info('User created: %s', user.id)
    return jsonify(user.to_dict()), 201


def update_user(user_id):
    actor = require_self_or_admin(user_id)
    user = User.find_or_fail(user_id)
    data = json_body()
    if not actor.is_admin() and any(field in data for field in ADMIN_ONLY_FIELDS):
        raise ForbiddenError('Acesso restrito a administradores')
    user.update(User.clean_update(data, user_id))
    return jsonify(user.to_dict()), 200


def delete_user(user_id):
    require_self_or_admin(user_id)
    User.find_or_fail(user_id).delete_with_tasks()
    logger.info('User deleted: %s', user_id)
    return jsonify({'message': 'Usuário deletado com sucesso'}), 200


def get_user_tasks(user_id):
    User.find_or_fail(user_id)
    now = utcnow()
    result = [
        {
            'id': task.id,
            'title': task.title,
            'description': task.description,
            'status': task.status,
            'priority': task.priority,
            'created_at': str(task.created_at),
            'due_date': str(task.due_date) if task.due_date else None,
            'overdue': task.is_overdue(now),
        }
        for task in Task.for_user(user_id)
    ]
    return jsonify(result), 200


def login():
    data = json_body()
    email, password = data.get('email'), data.get('password')
    if not email or not password:
        raise ValidationError('Email e senha são obrigatórios')

    user = User.find_by_email(email)
    if not user or not user.check_password(password):
        raise UnauthorizedError('Credenciais inválidas')
    if not user.active:
        raise ForbiddenError('Usuário inativo')

    return jsonify({
        'message': 'Login realizado com sucesso',
        'user': user.to_dict(),
        'token': issue_token(user),
    }), 200

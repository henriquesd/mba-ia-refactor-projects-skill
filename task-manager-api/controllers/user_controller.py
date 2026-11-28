import logging

from flask import current_app, jsonify

from controllers import json_body
from middlewares.auth import require_admin
from models.task import Task
from models.user import DEFAULT_ROLE, User
from utils.dates import utcnow
from utils.errors import ForbiddenError, UnauthorizedError, ValidationError

logger = logging.getLogger(__name__)


def list_users():
    task_counts = Task.count_by_user()
    result = [
        {**user.to_dict(), 'task_count': task_counts.get(user.id, (0, 0))[0]}
        for user in User.list_all()
    ]
    return jsonify(result), 200


def get_user(user_id):
    user = User.find_or_fail(user_id)
    return jsonify({**user.to_dict(), 'tasks': [task.to_dict() for task in Task.for_user(user.id)]}), 200


def create_user():
    fields = User.clean_create(json_body())
    if fields['role'] != DEFAULT_ROLE:
        require_admin()
    user = User.create(fields)
    logger.info('Usuário criado: %s - %s', user.id, user.name)
    return jsonify(user.to_dict()), 201


def update_user(user_id):
    user = User.find_or_fail(user_id)
    fields = User.clean_update(json_body(), user)
    if 'role' in fields:
        require_admin()
    user.update(fields)
    return jsonify(user.to_dict()), 200


def delete_user(user_id):
    User.find_or_fail(user_id).delete_with_tasks()
    logger.info('Usuário deletado: %s', user_id)
    return jsonify({'message': 'Usuário deletado com sucesso'}), 200


def get_user_tasks(user_id):
    user = User.find_or_fail(user_id)
    now = utcnow()
    return jsonify([task.to_summary_dict(now) for task in Task.for_user(user.id)]), 200


def login():
    data = json_body()
    email, password = data.get('email'), data.get('password')
    if not email or not password:
        raise ValidationError('Email e senha são obrigatórios')

    user = User.find_by_email(email)
    if not user or not isinstance(password, str) or not user.check_password(password):
        raise UnauthorizedError('Credenciais inválidas')
    if not user.active:
        raise ForbiddenError('Usuário inativo')

    return jsonify({
        'message': 'Login realizado com sucesso',
        'user': user.to_dict(),
        'token': current_app.extensions['token_service'].issue(user.id),
    }), 200

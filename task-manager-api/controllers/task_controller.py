import logging

from flask import jsonify, request

from controllers.common import is_int, json_body, query_int
from models.category import Category
from models.task import (
    DEFAULT_PRIORITY,
    DEFAULT_STATUS,
    MAX_PRIORITY,
    MAX_TITLE_LENGTH,
    MIN_PRIORITY,
    MIN_TITLE_LENGTH,
    STATUSES,
    Task,
)
from models.user import User
from utils.dates import parse_date, utcnow
from utils.errors import ValidationError

logger = logging.getLogger(__name__)


def _clean_title(title):
    if not title or not isinstance(title, str):
        raise ValidationError('Título é obrigatório')
    if len(title) < MIN_TITLE_LENGTH:
        raise ValidationError('Título muito curto')
    if len(title) > MAX_TITLE_LENGTH:
        raise ValidationError('Título muito longo')
    return title


def _clean_status(status):
    if status not in STATUSES:
        raise ValidationError('Status inválido')
    return status


def _clean_priority(priority):
    if not is_int(priority) or not MIN_PRIORITY <= priority <= MAX_PRIORITY:
        raise ValidationError(f'Prioridade deve ser entre {MIN_PRIORITY} e {MAX_PRIORITY}')
    return priority


def _clean_reference(model, value, label):
    """Optional foreign key: falsy clears it, otherwise it must point to an existing row."""
    if not value:
        return None
    if not is_int(value):
        raise ValidationError(f'{label} inválido')
    return model.get_or_404(value).id


def _clean_due_date(value, error_message):
    if not value:
        return None
    parsed = parse_date(value)
    if parsed is None:
        raise ValidationError(error_message)
    return parsed


def _clean_tags(tags):
    if isinstance(tags, list):
        return ','.join(str(tag) for tag in tags)
    if tags is None or isinstance(tags, str):
        return tags
    raise ValidationError('Tags inválidas')


def _task_fields(data, creating):
    """Validates a create/update payload and returns the normalized model fields."""
    fields = {}
    if creating or 'title' in data:
        fields['title'] = _clean_title(data.get('title'))
    if creating:
        fields['description'] = data.get('description', '')
    elif 'description' in data:
        fields['description'] = data['description']
    if creating or 'status' in data:
        fields['status'] = _clean_status(data.get('status', DEFAULT_STATUS))
    if creating or 'priority' in data:
        fields['priority'] = _clean_priority(data.get('priority', DEFAULT_PRIORITY))
    if creating or 'user_id' in data:
        fields['user_id'] = _clean_reference(User, data.get('user_id'), 'Usuário')
    if creating or 'category_id' in data:
        fields['category_id'] = _clean_reference(Category, data.get('category_id'), 'Categoria')
    if creating or 'due_date' in data:
        message = 'Formato de data inválido. Use YYYY-MM-DD' if creating else 'Formato de data inválido'
        fields['due_date'] = _clean_due_date(data.get('due_date'), message)
    if 'tags' in data:
        fields['tags'] = _clean_tags(data['tags']) if (data['tags'] or not creating) else None
    return fields


def list_tasks():
    now = utcnow()
    result = []
    for task in Task.list_with_relations():
        data = task.to_dict()
        data['overdue'] = task.is_overdue(now)
        data['user_name'] = task.user.name if task.user else None
        data['category_name'] = task.category.name if task.category else None
        result.append(data)
    return jsonify(result), 200


def get_task(task_id):
    task = Task.get_or_404(task_id)
    data = task.to_dict()
    data['overdue'] = task.is_overdue()
    return jsonify(data), 200


def create_task():
    task = Task.create(_task_fields(json_body(), creating=True))
    logger.info('Task created: %s', task.id)
    return jsonify(task.to_dict()), 201


def update_task(task_id):
    task = Task.get_or_404(task_id)
    task.update(_task_fields(json_body(), creating=False))
    logger.info('Task updated: %s', task.id)
    return jsonify(task.to_dict()), 200


def delete_task(task_id):
    Task.get_or_404(task_id).delete()
    logger.info('Task deleted: %s', task_id)
    return jsonify({'message': 'Task deletada com sucesso'}), 200


def search_tasks():
    tasks = Task.search(
        text=request.args.get('q', ''),
        status=request.args.get('status', ''),
        priority=query_int('priority', 'Prioridade inválida'),
        user_id=query_int('user_id', 'Usuário inválido'),
    )
    return jsonify([task.to_dict() for task in tasks]), 200


def task_stats():
    return jsonify(Task.stats()), 200

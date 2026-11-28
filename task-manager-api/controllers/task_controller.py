import logging

from flask import current_app, jsonify, request

from controllers import json_body
from models.task import Task, completion_rate
from utils.dates import utcnow
from utils.errors import ValidationError

logger = logging.getLogger(__name__)


def list_tasks():
    now = utcnow()
    return jsonify([task.to_list_item(now) for task in Task.list_with_relations()]), 200


def get_task(task_id):
    return jsonify(Task.find_or_fail(task_id).to_dict_with_overdue()), 200


def create_task():
    task = Task.create(Task.clean(json_body()))
    logger.info('Task criada: %s - %s', task.id, task.title)
    _notify_assignee(task)
    return jsonify(task.to_dict()), 201


def update_task(task_id):
    task = Task.find_or_fail(task_id)
    fields = Task.clean(json_body(), partial=True, date_error='Formato de data inválido')
    previous_user_id = task.user_id
    task.update(fields)
    logger.info('Task atualizada: %s', task.id)
    if task.user_id != previous_user_id:
        _notify_assignee(task)
    return jsonify(task.to_dict()), 200


def delete_task(task_id):
    Task.find_or_fail(task_id).delete()
    logger.info('Task deletada: %s', task_id)
    return jsonify({'message': 'Task deletada com sucesso'}), 200


def search_tasks():
    tasks = Task.search(
        text=request.args.get('q', ''),
        status=request.args.get('status', ''),
        priority=_int_arg('priority'),
        user_id=_int_arg('user_id'),
    )
    return jsonify([task.to_dict() for task in tasks]), 200


def task_stats():
    by_status = Task.count_by_status()
    total = Task.count()
    return jsonify({
        'total': total,
        **by_status,
        'overdue': Task.count_overdue(utcnow()),
        'completion_rate': completion_rate(by_status['done'], total),
    }), 200


def _int_arg(name):
    value = request.args.get(name, '')
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        raise ValidationError(f'Parâmetro {name} inválido') from None


def _notify_assignee(task):
    if task.user:
        current_app.extensions['notification_service'].notify_task_assigned(task.user, task)

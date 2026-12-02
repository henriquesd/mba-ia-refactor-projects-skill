import logging

from flask import jsonify, request

from controllers import json_body
from models.category import Category
from models.task import Task, completion_rate
from models.user import User
from utils.dates import utcnow

logger = logging.getLogger(__name__)


def list_tasks():
    now = utcnow()
    result = [
        task.to_dict() | {
            'overdue': task.is_overdue(now),
            'user_name': task.user.name if task.user else None,
            'category_name': task.category.name if task.category else None,
        }
        for task in Task.all_with_relations()
    ]
    return jsonify(result), 200


def get_task(task_id):
    task = Task.find_or_fail(task_id)
    return jsonify(task.to_dict() | {'overdue': task.is_overdue()}), 200


def create_task():
    fields = Task.clean(json_body())
    _ensure_relations_exist(fields)
    task = Task.create(fields)
    logger.info('Task created: %s - %s', task.id, task.title)
    return jsonify(task.to_dict()), 201


def update_task(task_id):
    task = Task.find_or_fail(task_id)
    fields = Task.clean(json_body(), partial=True)
    _ensure_relations_exist(fields)
    task.update(fields)
    logger.info('Task updated: %s', task.id)
    return jsonify(task.to_dict()), 200


def delete_task(task_id):
    Task.find_or_fail(task_id).delete()
    logger.info('Task deleted: %s', task_id)
    return jsonify({'message': 'Task deletada com sucesso'}), 200


def search_tasks():
    args = request.args
    priority = args.get('priority')
    user_id = args.get('user_id')
    tasks = Task.search(
        text=args.get('q'),
        status=args.get('status'),
        priority=Task.clean_filter_int(priority, 'Prioridade inválida') if priority else None,
        user_id=Task.clean_filter_int(user_id, 'user_id inválido') if user_id else None,
    )
    return jsonify([task.to_dict() for task in tasks]), 200


def task_stats():
    by_status = Task.count_by_status()
    total = Task.count()
    stats = by_status | {
        'total': total,
        'overdue': len(Task.overdue(utcnow())),
        'completion_rate': completion_rate(by_status['done'], total),
    }
    return jsonify(stats), 200


def _ensure_relations_exist(fields):
    if fields.get('user_id'):
        User.find_or_fail(fields['user_id'])
    if fields.get('category_id'):
        Category.find_or_fail(fields['category_id'])

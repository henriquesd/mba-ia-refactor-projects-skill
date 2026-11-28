from datetime import timedelta

from flask import jsonify

from models.category import Category
from models.task import Task, completion_rate
from models.user import User
from utils.dates import utcnow

RECENT_ACTIVITY_DAYS = 7


def summary_report():
    now = utcnow()
    since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
    overdue = Task.list_overdue(now)
    counts_by_user = Task.count_by_user()

    report = {
        'generated_at': str(now),
        'overview': {
            'total_tasks': Task.count(),
            'total_users': User.count(),
            'total_categories': Category.count(),
        },
        'tasks_by_status': Task.count_by_status(),
        'tasks_by_priority': Task.count_by_priority(),
        'overdue': {
            'count': len(overdue),
            'tasks': [task.to_overdue_dict(now) for task in overdue],
        },
        'recent_activity': {
            'tasks_created_last_7_days': Task.count_created_since(since),
            'tasks_completed_last_7_days': Task.count_done_since(since),
        },
        'user_productivity': [
            _productivity(user, *counts_by_user.get(user.id, (0, 0))) for user in User.list_all()
        ],
    }
    return jsonify(report), 200


def user_report(user_id):
    user = User.find_or_fail(user_id)
    report = {
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': Task.build_statistics(Task.for_user(user.id), utcnow()),
    }
    return jsonify(report), 200


def _productivity(user, total, completed):
    return {
        'user_id': user.id,
        'user_name': user.name,
        'total_tasks': total,
        'completed_tasks': completed,
        'completion_rate': completion_rate(completed, total),
    }

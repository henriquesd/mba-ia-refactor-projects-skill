from datetime import timedelta

from flask import jsonify

from models.category import Category
from models.task import DONE_STATUS, HIGH_PRIORITY_MAX, STATUSES, Task, completion_rate
from models.user import User
from utils.dates import utcnow

RECENT_ACTIVITY_DAYS = 7


def summary_report():
    now = utcnow()
    since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
    overdue = Task.overdue(now)
    totals = Task.totals_by_user()

    user_productivity = []
    for user in User.all():
        total, done = totals.get(user.id, (0, 0))
        user_productivity.append({
            'user_id': user.id,
            'user_name': user.name,
            'total_tasks': total,
            'completed_tasks': done,
            'completion_rate': completion_rate(done, total),
        })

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
            'tasks': [
                {
                    'id': task.id,
                    'title': task.title,
                    'due_date': str(task.due_date),
                    'days_overdue': (now - task.due_date).days,
                }
                for task in overdue
            ],
        },
        'recent_activity': {
            'tasks_created_last_7_days': Task.count_created_since(since),
            'tasks_completed_last_7_days': Task.count_done_since(since),
        },
        'user_productivity': user_productivity,
    }
    return jsonify(report), 200


def user_report(user_id):
    user = User.find_or_fail(user_id)
    tasks = Task.for_user(user_id)
    now = utcnow()

    by_status = {status: 0 for status in STATUSES}
    for task in tasks:
        if task.status in by_status:
            by_status[task.status] += 1
    total = len(tasks)

    report = {
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': by_status | {
            'total_tasks': total,
            'overdue': sum(task.is_overdue(now) for task in tasks),
            'high_priority': sum(task.priority <= HIGH_PRIORITY_MAX for task in tasks),
            'completion_rate': completion_rate(by_status[DONE_STATUS], total),
        },
    }
    return jsonify(report), 200

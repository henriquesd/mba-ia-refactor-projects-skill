from datetime import timedelta

from sqlalchemy import func, select

from database import db
from models.category import Category
from models.task import HIGH_PRIORITY_MAX, STATUSES, Task, completion_rate
from models.user import User
from utils.dates import utcnow

RECENT_ACTIVITY_DAYS = 7
PRIORITY_LABELS = {1: 'critical', 2: 'high', 3: 'medium', 4: 'low', 5: 'minimal'}


def summary():
    now = utcnow()
    since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
    by_status = Task.count_by(Task.status)
    by_priority = Task.count_by(Task.priority)

    overdue_tasks = db.session.scalars(select(Task).where(Task.overdue_clause(now))).all()
    overdue_list = [
        {
            'id': task.id,
            'title': task.title,
            'due_date': str(task.due_date),
            'days_overdue': (now - task.due_date).days,
        }
        for task in overdue_tasks
    ]

    return {
        'generated_at': str(now),
        'overview': {
            'total_tasks': sum(by_status.values()),
            'total_users': db.session.scalar(select(func.count()).select_from(User)),
            'total_categories': db.session.scalar(select(func.count()).select_from(Category)),
        },
        'tasks_by_status': {status: by_status.get(status, 0) for status in STATUSES},
        'tasks_by_priority': {label: by_priority.get(level, 0) for level, label in PRIORITY_LABELS.items()},
        'overdue': {
            'count': len(overdue_list),
            'tasks': overdue_list,
        },
        'recent_activity': {
            'tasks_created_last_7_days': Task.count(Task.created_at >= since),
            'tasks_completed_last_7_days': Task.count(Task.status == 'done', Task.updated_at >= since),
        },
        'user_productivity': _user_productivity(),
    }


def _user_productivity():
    counts = db.session.execute(
        select(Task.user_id, Task.status, func.count()).group_by(Task.user_id, Task.status)
    ).all()
    totals, completed = {}, {}
    for user_id, status, amount in counts:
        totals[user_id] = totals.get(user_id, 0) + amount
        if status == 'done':
            completed[user_id] = completed.get(user_id, 0) + amount

    result = []
    for user in User.list_all():
        total = totals.get(user.id, 0)
        done = completed.get(user.id, 0)
        result.append({
            'user_id': user.id,
            'user_name': user.name,
            'total_tasks': total,
            'completed_tasks': done,
            'completion_rate': completion_rate(done, total),
        })
    return result


def user_report(user):
    now = utcnow()
    tasks = Task.list_for_user(user.id)
    by_status = {status: 0 for status in STATUSES}
    for task in tasks:
        if task.status in by_status:
            by_status[task.status] += 1

    return {
        'user': {
            'id': user.id,
            'name': user.name,
            'email': user.email,
        },
        'statistics': {
            'total_tasks': len(tasks),
            'done': by_status['done'],
            'pending': by_status['pending'],
            'in_progress': by_status['in_progress'],
            'cancelled': by_status['cancelled'],
            'overdue': sum(1 for task in tasks if task.is_overdue(now)),
            'high_priority': sum(1 for task in tasks if task.priority <= HIGH_PRIORITY_MAX),
            'completion_rate': completion_rate(by_status['done'], len(tasks)),
        },
    }

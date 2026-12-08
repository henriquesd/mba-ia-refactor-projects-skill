from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.orm import joinedload

from database import db
from utils.dates import utcnow
from utils.errors import NotFoundError

STATUSES = ('pending', 'in_progress', 'done', 'cancelled')
CLOSED_STATUSES = ('done', 'cancelled')
DEFAULT_STATUS = 'pending'
MIN_PRIORITY = 1
MAX_PRIORITY = 5
DEFAULT_PRIORITY = 3
HIGH_PRIORITY_MAX = 2
MIN_TITLE_LENGTH = 3
MAX_TITLE_LENGTH = 200


class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(MAX_TITLE_LENGTH), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=DEFAULT_STATUS)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', backref='tasks')
    category = db.relationship('Category', backref='tasks')

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'user_id': self.user_id,
            'category_id': self.category_id,
            'created_at': str(self.created_at),
            'updated_at': str(self.updated_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'tags': self.tags.split(',') if self.tags else [],
        }

    def to_summary_dict(self, now=None):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'created_at': str(self.created_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'overdue': self.is_overdue(now),
        }

    def is_overdue(self, now=None):
        now = now or utcnow()
        return bool(self.due_date and self.due_date < now and self.status not in CLOSED_STATUSES)

    @staticmethod
    def overdue_clause(now):
        """SQL form of is_overdue(), for counting in the database."""
        return and_(Task.due_date.is_not(None), Task.due_date < now, Task.status.not_in(CLOSED_STATUSES))

    @classmethod
    def get_or_404(cls, task_id):
        task = db.session.get(cls, task_id)
        if task is None:
            raise NotFoundError('Task não encontrada')
        return task

    @classmethod
    def list_with_relations(cls):
        query = select(cls).options(joinedload(cls.user), joinedload(cls.category))
        return db.session.scalars(query).all()

    @classmethod
    def list_for_user(cls, user_id):
        return db.session.scalars(select(cls).where(cls.user_id == user_id)).all()

    @classmethod
    def search(cls, text=None, status=None, priority=None, user_id=None):
        query = select(cls)
        if text:
            pattern = f'%{text}%'
            query = query.where(or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            query = query.where(cls.status == status)
        if priority is not None:
            query = query.where(cls.priority == priority)
        if user_id is not None:
            query = query.where(cls.user_id == user_id)
        return db.session.scalars(query).all()

    @classmethod
    def count_by(cls, column, *conditions):
        query = select(column, func.count()).where(*conditions).group_by(column)
        return dict(db.session.execute(query).all())

    @classmethod
    def count(cls, *conditions):
        return db.session.scalar(select(func.count()).select_from(cls).where(*conditions))

    @classmethod
    def stats(cls):
        by_status = cls.count_by(cls.status)
        total = sum(by_status.values())
        done = by_status.get('done', 0)
        return {
            'total': total,
            'pending': by_status.get('pending', 0),
            'in_progress': by_status.get('in_progress', 0),
            'done': done,
            'cancelled': by_status.get('cancelled', 0),
            'overdue': cls.count(cls.overdue_clause(utcnow())),
            'completion_rate': completion_rate(done, total),
        }

    @classmethod
    def create(cls, fields):
        task = cls(**fields)
        db.session.add(task)
        db.session.commit()
        return task

    def update(self, fields):
        for name, value in fields.items():
            setattr(self, name, value)
        db.session.commit()
        return self

    def delete(self):
        db.session.delete(self)
        db.session.commit()

    @classmethod
    def delete_for_user(cls, user_id):
        """Deletes a user's tasks inside the caller's transaction (no commit)."""
        db.session.execute(delete(cls).where(cls.user_id == user_id))


def completion_rate(done, total):
    return round((done / total) * 100, 2) if total > 0 else 0

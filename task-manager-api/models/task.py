from collections import Counter

from sqlalchemy.orm import joinedload

from database import CrudMixin, db
from models.category import Category
from models.user import User
from utils.dates import parse_date, utcnow
from utils.errors import NotFoundError, ValidationError

VALID_STATUSES = ('pending', 'in_progress', 'done', 'cancelled')
CLOSED_STATUSES = ('done', 'cancelled')
DEFAULT_STATUS = 'pending'
MIN_PRIORITY = 1
MAX_PRIORITY = 5
DEFAULT_PRIORITY = 3
HIGH_PRIORITY_MAX = 2  # priorities 1 and 2 count as "high priority" in reports
PRIORITY_LABELS = {1: 'critical', 2: 'high', 3: 'medium', 4: 'low', 5: 'minimal'}
MIN_TITLE_LENGTH = 3
MAX_TITLE_LENGTH = 200
DATE_ERROR = 'Formato de data inválido. Use YYYY-MM-DD'

_MISSING = object()


def completion_rate(done, total):
    return round((done / total) * 100, 2) if total > 0 else 0


class Task(CrudMixin, db.Model):
    __tablename__ = 'tasks'
    NOT_FOUND_MESSAGE = 'Task não encontrada'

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

    # --- serialization -------------------------------------------------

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

    def to_dict_with_overdue(self, now=None):
        return {**self.to_dict(), 'overdue': self.is_overdue(now)}

    def to_list_item(self, now=None):
        return {
            **self.to_dict_with_overdue(now),
            'user_name': self.user.name if self.user else None,
            'category_name': self.category.name if self.category else None,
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

    def to_overdue_dict(self, now):
        return {
            'id': self.id,
            'title': self.title,
            'due_date': str(self.due_date),
            'days_overdue': (now - self.due_date).days,
        }

    # --- domain rules --------------------------------------------------

    def is_overdue(self, now=None):
        now = now or utcnow()
        return bool(self.due_date and self.due_date < now and self.status not in CLOSED_STATUSES)

    @classmethod
    def _overdue_clause(cls, now):
        return db.and_(cls.due_date.is_not(None), cls.due_date < now, cls.status.not_in(CLOSED_STATUSES))

    @staticmethod
    def build_statistics(tasks, now):
        by_status = Counter(task.status for task in tasks)
        total = len(tasks)
        return {
            'total_tasks': total,
            'done': by_status['done'],
            'pending': by_status['pending'],
            'in_progress': by_status['in_progress'],
            'cancelled': by_status['cancelled'],
            'overdue': sum(1 for task in tasks if task.is_overdue(now)),
            'high_priority': sum(1 for task in tasks if task.priority <= HIGH_PRIORITY_MAX),
            'completion_rate': completion_rate(by_status['done'], total),
        }

    @classmethod
    def clean(cls, data, partial=False, date_error=DATE_ERROR):
        """Validate a create (partial=False) or update payload and return the fields to set."""

        def value(key, default=None):
            if key in data:
                return data[key]
            return _MISSING if partial else default

        fields = {}

        title = value('title')
        if title is not _MISSING:
            if not isinstance(title, str) or (not partial and not title):
                raise ValidationError('Título é obrigatório')
            if len(title) < MIN_TITLE_LENGTH:
                raise ValidationError('Título muito curto')
            if len(title) > MAX_TITLE_LENGTH:
                raise ValidationError('Título muito longo')
            fields['title'] = title

        description = value('description', '')
        if description is not _MISSING:
            fields['description'] = description

        status = value('status', DEFAULT_STATUS)
        if status is not _MISSING:
            if status not in VALID_STATUSES:
                raise ValidationError('Status inválido')
            fields['status'] = status

        priority = value('priority', DEFAULT_PRIORITY)
        if priority is not _MISSING:
            if isinstance(priority, bool) or not isinstance(priority, int) \
                    or not MIN_PRIORITY <= priority <= MAX_PRIORITY:
                raise ValidationError('Prioridade deve ser entre 1 e 5')
            fields['priority'] = priority

        user_id = value('user_id')
        if user_id is not _MISSING:
            if user_id and User.find(user_id) is None:
                raise NotFoundError(User.NOT_FOUND_MESSAGE)
            fields['user_id'] = user_id

        category_id = value('category_id')
        if category_id is not _MISSING:
            if category_id and Category.find(category_id) is None:
                raise NotFoundError(Category.NOT_FOUND_MESSAGE)
            fields['category_id'] = category_id

        due_date = value('due_date')
        if due_date is not _MISSING:
            fields['due_date'] = None
            if due_date:
                fields['due_date'] = parse_date(due_date)
                if fields['due_date'] is None:
                    raise ValidationError(date_error)

        tags = value('tags')
        if tags is not _MISSING:
            if isinstance(tags, list):
                tags = ','.join(str(tag) for tag in tags)
            elif tags is not None and not isinstance(tags, str):
                raise ValidationError('Tags inválidas')
            fields['tags'] = tags

        return fields

    # --- persistence ---------------------------------------------------

    @classmethod
    def create(cls, fields):
        return cls(**fields).save()

    def update(self, fields):
        for key, val in fields.items():
            setattr(self, key, val)
        self.updated_at = utcnow()
        return self.save()

    # --- queries -------------------------------------------------------

    @classmethod
    def list_with_relations(cls):
        stmt = db.select(cls).options(joinedload(cls.user), joinedload(cls.category)).order_by(cls.id)
        return db.session.scalars(stmt).all()

    @classmethod
    def search(cls, text='', status='', priority=None, user_id=None):
        stmt = db.select(cls).order_by(cls.id)
        if text:
            pattern = f'%{text}%'
            stmt = stmt.where(db.or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            stmt = stmt.where(cls.status == status)
        if priority is not None:
            stmt = stmt.where(cls.priority == priority)
        if user_id is not None:
            stmt = stmt.where(cls.user_id == user_id)
        return db.session.scalars(stmt).all()

    @classmethod
    def for_user(cls, user_id):
        return db.session.scalars(db.select(cls).where(cls.user_id == user_id).order_by(cls.id)).all()

    @classmethod
    def count_by_status(cls):
        rows = db.session.execute(db.select(cls.status, db.func.count()).group_by(cls.status))
        counts = dict(rows.all())
        return {status: counts.get(status, 0) for status in VALID_STATUSES}

    @classmethod
    def count_by_priority(cls):
        rows = db.session.execute(db.select(cls.priority, db.func.count()).group_by(cls.priority))
        counts = dict(rows.all())
        return {label: counts.get(priority, 0) for priority, label in PRIORITY_LABELS.items()}

    @classmethod
    def count_overdue(cls, now):
        stmt = db.select(db.func.count()).select_from(cls).where(cls._overdue_clause(now))
        return db.session.scalar(stmt)

    @classmethod
    def list_overdue(cls, now):
        return db.session.scalars(db.select(cls).where(cls._overdue_clause(now)).order_by(cls.id)).all()

    @classmethod
    def count_created_since(cls, since):
        return db.session.scalar(db.select(db.func.count()).select_from(cls).where(cls.created_at >= since))

    @classmethod
    def count_done_since(cls, since):
        stmt = db.select(db.func.count()).select_from(cls).where(cls.status == 'done', cls.updated_at >= since)
        return db.session.scalar(stmt)

    @classmethod
    def count_by_user(cls):
        """{user_id: (total_tasks, done_tasks)} in one query."""
        done = db.func.sum(db.case((cls.status == 'done', 1), else_=0))
        rows = db.session.execute(db.select(cls.user_id, db.func.count(cls.id), done).group_by(cls.user_id))
        return {user_id: (total, done_count or 0) for user_id, total, done_count in rows}

    @classmethod
    def count_by_category(cls):
        rows = db.session.execute(db.select(cls.category_id, db.func.count(cls.id)).group_by(cls.category_id))
        return dict(rows.all())

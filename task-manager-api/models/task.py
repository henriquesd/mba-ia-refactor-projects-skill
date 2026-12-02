from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import joinedload

from database import db
from utils.dates import utcnow
from utils.errors import NotFoundError, ValidationError

STATUSES = ('pending', 'in_progress', 'done', 'cancelled')
DEFAULT_STATUS = 'pending'
DONE_STATUS = 'done'
CLOSED_STATUSES = ('done', 'cancelled')

MIN_PRIORITY = 1
MAX_PRIORITY = 5
DEFAULT_PRIORITY = 3
HIGH_PRIORITY_MAX = 2  # priorities 1 and 2 count as "high priority"
PRIORITY_LABELS = {1: 'critical', 2: 'high', 3: 'medium', 4: 'low', 5: 'minimal'}

MIN_TITLE_LENGTH = 3
MAX_TITLE_LENGTH = 200
DUE_DATE_FORMAT = '%Y-%m-%d'


def completion_rate(done, total):
    return round((done / total) * 100, 2) if total > 0 else 0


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

    def is_overdue(self, now=None):
        now = now or utcnow()
        return bool(self.due_date and self.due_date < now and self.status not in CLOSED_STATUSES)

    # --- validation -------------------------------------------------------

    @classmethod
    def clean(cls, data, partial=False):
        """Validate a create (partial=False) or update (partial=True) payload."""
        fields = {}
        if not partial or 'title' in data:
            fields['title'] = _clean_title(data.get('title'))
        if not partial or 'description' in data:
            fields['description'] = data.get('description', '')
        if not partial or 'status' in data:
            fields['status'] = _clean_status(data.get('status', DEFAULT_STATUS))
        if not partial or 'priority' in data:
            fields['priority'] = _clean_priority(data.get('priority', DEFAULT_PRIORITY))
        for key in ('user_id', 'category_id'):
            if not partial or key in data:
                fields[key] = _clean_id(data.get(key), key)
        if not partial or 'due_date' in data:
            fields['due_date'] = _clean_due_date(data.get('due_date'))
        if not partial or 'tags' in data:
            fields['tags'] = _clean_tags(data.get('tags'))
        return fields

    @staticmethod
    def clean_filter_int(value, message):
        try:
            return int(value)
        except ValueError:
            raise ValidationError(message)

    # --- queries ----------------------------------------------------------

    @classmethod
    def find_or_fail(cls, task_id):
        task = db.session.get(cls, task_id)
        if task is None:
            raise NotFoundError('Task não encontrada')
        return task

    @classmethod
    def all_with_relations(cls):
        query = db.select(cls).options(joinedload(cls.user), joinedload(cls.category))
        return db.session.scalars(query).all()

    @classmethod
    def for_user(cls, user_id):
        return db.session.scalars(db.select(cls).filter_by(user_id=user_id)).all()

    @classmethod
    def search(cls, text=None, status=None, priority=None, user_id=None):
        query = db.select(cls)
        if text:
            query = query.where(db.or_(cls.title.like(f'%{text}%'), cls.description.like(f'%{text}%')))
        if status:
            query = query.where(cls.status == status)
        if priority is not None:
            query = query.where(cls.priority == priority)
        if user_id is not None:
            query = query.where(cls.user_id == user_id)
        return db.session.scalars(query).all()

    @classmethod
    def count(cls):
        return db.session.scalar(db.select(func.count(cls.id)))

    @classmethod
    def count_by(cls, column):
        rows = db.session.execute(db.select(column, func.count(cls.id)).group_by(column)).all()
        return dict(rows)

    @classmethod
    def count_by_status(cls):
        counts = cls.count_by(cls.status)
        return {status: counts.get(status, 0) for status in STATUSES}

    @classmethod
    def count_by_priority(cls):
        counts = cls.count_by(cls.priority)
        return {label: counts.get(priority, 0) for priority, label in PRIORITY_LABELS.items()}

    @classmethod
    def totals_by_user(cls):
        """{user_id: (total_tasks, done_tasks)} in one query."""
        done = func.sum(db.case((cls.status == DONE_STATUS, 1), else_=0))
        rows = db.session.execute(
            db.select(cls.user_id, func.count(cls.id), done).group_by(cls.user_id)
        ).all()
        return {user_id: (total, done_count or 0) for user_id, total, done_count in rows}

    @classmethod
    def overdue(cls, now):
        query = db.select(cls).where(
            cls.due_date.is_not(None), cls.due_date < now, cls.status.not_in(CLOSED_STATUSES)
        )
        return db.session.scalars(query).all()

    @classmethod
    def count_created_since(cls, since):
        return db.session.scalar(db.select(func.count(cls.id)).where(cls.created_at >= since))

    @classmethod
    def count_done_since(cls, since):
        query = db.select(func.count(cls.id)).where(cls.status == DONE_STATUS, cls.updated_at >= since)
        return db.session.scalar(query)

    # --- writes -----------------------------------------------------------

    @classmethod
    def create(cls, fields):
        task = cls(**fields)
        db.session.add(task)
        db.session.commit()
        return task

    def update(self, fields):
        for key, value in fields.items():
            setattr(self, key, value)
        self.updated_at = utcnow()
        db.session.commit()
        return self

    def delete(self):
        db.session.delete(self)
        db.session.commit()


def _clean_title(title):
    if not isinstance(title, str) or not title:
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
    if isinstance(priority, bool) or not isinstance(priority, int) \
            or not MIN_PRIORITY <= priority <= MAX_PRIORITY:
        raise ValidationError('Prioridade deve ser entre 1 e 5')
    return priority


def _clean_id(value, field):
    if not value:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f'{field} inválido')
    return value


def _clean_due_date(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, DUE_DATE_FORMAT)
    except (TypeError, ValueError):
        raise ValidationError('Formato de data inválido. Use YYYY-MM-DD')


def _clean_tags(tags):
    if not tags:
        return None
    if isinstance(tags, list):
        return ','.join(str(tag) for tag in tags)
    if isinstance(tags, str):
        return tags
    raise ValidationError('Tags inválidas')

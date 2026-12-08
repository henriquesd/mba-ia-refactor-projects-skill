import re

from sqlalchemy import select, update

from database import db
from utils.dates import utcnow
from utils.errors import NotFoundError

DEFAULT_COLOR = '#000000'
COLOR_PATTERN = re.compile(r'^#[0-9a-fA-F]{6}$')


class Category(db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=True)
    color = db.Column(db.String(7), default=DEFAULT_COLOR)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'color': self.color,
            'created_at': str(self.created_at),
        }

    @staticmethod
    def is_valid_color(color):
        return isinstance(color, str) and bool(COLOR_PATTERN.match(color))

    @classmethod
    def get_or_404(cls, category_id):
        category = db.session.get(cls, category_id)
        if category is None:
            raise NotFoundError('Categoria não encontrada')
        return category

    @classmethod
    def list_all(cls):
        return db.session.scalars(select(cls)).all()

    @classmethod
    def create(cls, fields):
        category = cls(**fields)
        db.session.add(category)
        db.session.commit()
        return category

    def update(self, fields):
        for name, value in fields.items():
            setattr(self, name, value)
        db.session.commit()
        return self

    def delete(self):
        """Detaches the category's tasks and deletes it in one transaction."""
        from models.task import Task

        db.session.execute(update(Task).where(Task.category_id == self.id).values(category_id=None))
        db.session.delete(self)
        db.session.commit()

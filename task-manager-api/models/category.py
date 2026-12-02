from sqlalchemy import func

from database import db, transaction
from models.task import Task
from utils.dates import utcnow
from utils.errors import NotFoundError, ValidationError

DEFAULT_COLOR = '#000000'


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
    def clean(data, partial=False):
        fields = {}
        if not partial or 'name' in data:
            name = data.get('name')
            if not isinstance(name, str) or not name:
                raise ValidationError('Nome é obrigatório')
            fields['name'] = name
        if not partial or 'description' in data:
            fields['description'] = data.get('description', '')
        if not partial or 'color' in data:
            color = data.get('color', DEFAULT_COLOR)
            if not isinstance(color, str):
                raise ValidationError('Cor inválida')
            fields['color'] = color
        return fields

    @classmethod
    def find_or_fail(cls, category_id):
        category = db.session.get(cls, category_id)
        if category is None:
            raise NotFoundError('Categoria não encontrada')
        return category

    @classmethod
    def all(cls):
        return db.session.scalars(db.select(cls)).all()

    @classmethod
    def count(cls):
        return db.session.scalar(db.select(func.count(cls.id)))

    @classmethod
    def create(cls, fields):
        category = cls(**fields)
        db.session.add(category)
        db.session.commit()
        return category

    def update(self, fields):
        for key, value in fields.items():
            setattr(self, key, value)
        db.session.commit()
        return self

    def delete(self):
        """Delete the category and detach its tasks in the same transaction."""
        with transaction() as session:
            session.execute(db.update(Task).where(Task.category_id == self.id).values(category_id=None))
            session.delete(self)

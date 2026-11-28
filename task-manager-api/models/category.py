import re

from database import CrudMixin, db, transaction
from utils.dates import utcnow
from utils.errors import ValidationError

DEFAULT_COLOR = '#000000'
COLOR_PATTERN = re.compile(r'^#[0-9a-fA-F]{6}$')


class Category(CrudMixin, db.Model):
    __tablename__ = 'categories'
    NOT_FOUND_MESSAGE = 'Categoria não encontrada'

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

    @classmethod
    def clean(cls, data, partial=False):
        """Validate a create (partial=False) or update payload and return the fields to set."""
        fields = {}
        if not partial or 'name' in data:
            if not data.get('name'):
                raise ValidationError('Nome é obrigatório')
            fields['name'] = data['name']
        if not partial or 'description' in data:
            fields['description'] = data.get('description', '')
        if not partial or 'color' in data:
            color = data.get('color', DEFAULT_COLOR)
            if not isinstance(color, str) or not COLOR_PATTERN.match(color):
                raise ValidationError('Cor inválida. Use o formato #RRGGBB')
            fields['color'] = color
        return fields

    @classmethod
    def create(cls, fields):
        return cls(**fields).save()

    def update(self, fields):
        for key, value in fields.items():
            setattr(self, key, value)
        return self.save()

    def delete(self):
        # Detach the tasks first so none keeps pointing at a missing category.
        with transaction() as session:
            for task in self.tasks:
                task.category_id = None
            session.delete(self)

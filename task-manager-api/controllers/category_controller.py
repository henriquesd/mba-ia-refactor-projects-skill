from flask import jsonify

from controllers.common import json_body
from models.category import DEFAULT_COLOR, Category
from models.task import Task
from utils.errors import ValidationError


def _clean_name(name):
    if not name or not isinstance(name, str):
        raise ValidationError('Nome é obrigatório')
    return name


def _clean_color(color):
    if not Category.is_valid_color(color):
        raise ValidationError('Cor inválida. Use o formato #RRGGBB')
    return color


def list_categories():
    task_counts = Task.count_by(Task.category_id)
    result = []
    for category in Category.list_all():
        data = category.to_dict()
        data['task_count'] = task_counts.get(category.id, 0)
        result.append(data)
    return jsonify(result), 200


def create_category():
    data = json_body()
    category = Category.create({
        'name': _clean_name(data.get('name')),
        'description': data.get('description', ''),
        'color': _clean_color(data.get('color', DEFAULT_COLOR)),
    })
    return jsonify(category.to_dict()), 201


def update_category(category_id):
    category = Category.get_or_404(category_id)
    data = json_body()
    fields = {}
    if 'name' in data:
        fields['name'] = _clean_name(data['name'])
    if 'description' in data:
        fields['description'] = data['description']
    if 'color' in data:
        fields['color'] = _clean_color(data['color'])
    category.update(fields)
    return jsonify(category.to_dict()), 200


def delete_category(category_id):
    Category.get_or_404(category_id).delete()
    return jsonify({'message': 'Categoria deletada'}), 200

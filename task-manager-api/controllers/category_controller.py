from flask import jsonify

from controllers import json_body
from models.category import Category
from models.task import Task


def list_categories():
    counts = Task.count_by(Task.category_id)
    result = [category.to_dict() | {'task_count': counts.get(category.id, 0)} for category in Category.all()]
    return jsonify(result), 200


def create_category():
    category = Category.create(Category.clean(json_body()))
    return jsonify(category.to_dict()), 201


def update_category(category_id):
    category = Category.find_or_fail(category_id)
    category.update(Category.clean(json_body(), partial=True))
    return jsonify(category.to_dict()), 200


def delete_category(category_id):
    Category.find_or_fail(category_id).delete()
    return jsonify({'message': 'Categoria deletada'}), 200

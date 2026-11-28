from flask import jsonify

from controllers import json_body
from models.category import Category
from models.task import Task


def list_categories():
    task_counts = Task.count_by_category()
    result = [
        {**category.to_dict(), 'task_count': task_counts.get(category.id, 0)}
        for category in Category.list_all()
    ]
    return jsonify(result), 200


def create_category():
    category = Category.create(Category.clean(json_body()))
    return jsonify(category.to_dict()), 201


def update_category(cat_id):
    category = Category.find_or_fail(cat_id)
    category.update(Category.clean(json_body(), partial=True))
    return jsonify(category.to_dict()), 200


def delete_category(cat_id):
    Category.find_or_fail(cat_id).delete()
    return jsonify({'message': 'Categoria deletada'}), 200

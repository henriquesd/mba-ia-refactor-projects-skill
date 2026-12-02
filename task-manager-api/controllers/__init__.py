from flask import request

from utils.errors import ValidationError


def json_body():
    """The request JSON object, or a 400 when it is missing or not an object."""
    data = request.get_json(silent=True)
    if not data or not isinstance(data, dict):
        raise ValidationError('Dados inválidos')
    return data

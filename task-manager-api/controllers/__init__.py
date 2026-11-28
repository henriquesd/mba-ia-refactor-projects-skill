from flask import request

from utils.errors import ValidationError


def json_body():
    """The JSON object sent by the client; rejects empty or non-JSON bodies with 400."""
    data = request.get_json(silent=True)
    if not data or not isinstance(data, dict):
        raise ValidationError('Dados inválidos')
    return data

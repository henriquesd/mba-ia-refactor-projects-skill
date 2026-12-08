from flask import request

from utils.errors import ValidationError


def json_body():
    """The request's JSON object, or a 400 when it is missing or not an object."""
    data = request.get_json(silent=True)
    if not data or not isinstance(data, dict):
        raise ValidationError('Dados inválidos')
    return data


def is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def query_int(name, message):
    """Optional integer query-string parameter; a non-integer value is a 400."""
    raw = request.args.get(name, '')
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        raise ValidationError(message)

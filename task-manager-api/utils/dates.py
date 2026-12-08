from datetime import datetime, timezone

DATE_FORMAT = '%Y-%m-%d'


def utcnow():
    """Naive UTC timestamp, so comparisons with the existing SQLite columns keep working."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def parse_date(value):
    """Parses YYYY-MM-DD; returns None when the value is not a valid date string."""
    if not isinstance(value, str):
        return None
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except ValueError:
        return None

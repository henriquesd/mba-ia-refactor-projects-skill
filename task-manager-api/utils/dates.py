from datetime import datetime, timezone

DATE_FORMAT = '%Y-%m-%d'


def utcnow():
    """Naive UTC "now" — matches how the existing SQLite timestamps are stored."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def parse_date(value):
    """Return a datetime for a YYYY-MM-DD string, or None when it does not parse."""
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except (TypeError, ValueError):
        return None

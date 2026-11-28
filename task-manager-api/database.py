from contextlib import contextmanager

from flask_sqlalchemy import SQLAlchemy

from utils.errors import NotFoundError

db = SQLAlchemy()


@contextmanager
def transaction():
    """Commit everything done inside the block, or roll it all back on error."""
    try:
        yield db.session
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise


class CrudMixin:
    NOT_FOUND_MESSAGE = 'Registro não encontrado'

    @classmethod
    def find(cls, record_id):
        return db.session.get(cls, record_id)

    @classmethod
    def find_or_fail(cls, record_id):
        record = cls.find(record_id)
        if record is None:
            raise NotFoundError(cls.NOT_FOUND_MESSAGE)
        return record

    @classmethod
    def list_all(cls):
        return db.session.scalars(db.select(cls).order_by(cls.id)).all()

    @classmethod
    def count(cls):
        return db.session.scalar(db.select(db.func.count()).select_from(cls))

    def save(self):
        with transaction() as session:
            session.add(self)
        return self

    def delete(self):
        with transaction() as session:
            session.delete(self)


from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.dao.dao import DAO
from app.utils.error_handler import layman_integrity_message


class BaseDAOImpl(DAO):

    def __init__(self, sf, model, primary_key):

        self.sf = sf
        self.model = model
        self.primary_key = primary_key

    # Common database execution
    def _run(self, operation, callback):

        with self.sf() as session:

            try:
                result = callback(session)
                session.commit()

                return result

            except IntegrityError as e:

                session.rollback()

                raise ValueError(
                    layman_integrity_message(e, operation)
                ) from e

            except SQLAlchemyError as e:

                session.rollback()

                raise RuntimeError(
                    f"Database error: {e}"
                ) from e

            except Exception:

                session.rollback()
                raise

    # CREATE
    def create(self, data):

        def op(session):

            record = self.model(**data)

            session.add(record)
            session.flush()

            return record

        return self._run("create", op)

    # READ ALL
    def get_all(self):

        def op(session):

            statement = select(self.model).order_by(
                getattr(self.model, self.primary_key)
            )

            return session.scalars(statement).all()

        return self._run("read", op)

    # READ ONE
    def get_by_id(self, record_id):

        def op(session):

            return session.get(
                self.model,
                record_id
            )

        return self._run("read", op)

    # UPDATE
    def update(self, record_id, data):

        def op(session):

            record = session.get(
                self.model,
                record_id
            )

            if record is None:
                return False

            for key, value in data.items():

                if key == self.primary_key:
                    continue

                if key not in self.model.__table__.columns:
                    raise ValueError(f"Invalid field: {key}")

                setattr(record, key, value)

            session.flush()

            return record

        return self._run("update", op)

    # DELETE
    def delete(self, record_id):

        def op(session):

            record = session.get(
                self.model,
                record_id
            )

            if record is None:
                return False

            session.delete(record)
            session.flush()

            return True

        return self._run("delete", op)

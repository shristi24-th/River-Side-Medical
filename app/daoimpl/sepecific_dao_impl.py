
from sqlalchemy import select, and_

from app.daoimpl.base_dao_impl import BaseDAOImpl

from app.models.models import (
    User,
    Patient,
    Staff,
    Service,
    Appointment,
    Role,
    StaffRole,
    ServiceProvider
)


# USER DAO
class UserDAOImpl(BaseDAOImpl):

    def __init__(self, sf):
        super().__init__(sf, User, "user_admin_id")


    def get_by_username(self, username):

            def op(session):
                statement = select(User).where(
                    User.username == username
                )

                return session.scalar(statement)

            return self._run("read", op)



# PATIENT DAO
class PatientDAOImpl(BaseDAOImpl):

    def __init__(self, sf):
        super().__init__(sf, Patient, "patient_id")


# STAFF DAO
class StaffDAOImpl(BaseDAOImpl):

    def __init__(self, sf):
        super().__init__(sf, Staff, "staff_id")


# SERVICE DAO
class ServiceDAOImpl(BaseDAOImpl):

    def __init__(self, sf):
        super().__init__(sf, Service, "service_id")


# APPOINTMENT DAO
class AppointmentDAOImpl(BaseDAOImpl):

    def __init__(self, sf):
        super().__init__(sf, Appointment, "appointment_id")


# ROLE DAO
class RoleDAOImpl(BaseDAOImpl):

    def __init__(self, sf):
        super().__init__(sf, Role, "role_id")


# =====================================
# BRIDGE DAO
# =====================================

class BridgeDAOImpl(BaseDAOImpl):

    def __init__(self, sf, model, key_fields):

        super().__init__(sf, model, key_fields[0])

        self.key_fields = key_fields

    # Build composite WHERE condition
    def _where(self, keys):

        missing = [
            key for key in self.key_fields
            if key not in keys
        ]

        if missing:
            raise ValueError(
                f"Missing key fields: {missing}"
            )

        return and_(
            *[
                getattr(self.model, key) == keys[key]
                for key in self.key_fields
            ]
        )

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
                *[
                    getattr(self.model, key)
                    for key in self.key_fields
                ]
            )

            return session.scalars(statement).all()

        return self._run("read", op)

    # READ ONE
    def get_by_id(self, keys):

        def op(session):

            statement = select(self.model).where(
                self._where(keys)
            )

            return session.scalar(statement)

        return self._run("read", op)

    # FIND BY FOREIGN KEY
    def find(self, **filters):

        def op(session):

            statement = select(self.model).filter_by(
                **filters
            )

            return session.scalars(statement).all()

        return self._run("read", op)

    # UPDATE
    def update(self, record_id, data):

        raise NotImplementedError(
            "Bridge records cannot be updated. "
            "Delete and create again."
        )

    # DELETE
    def delete(self, keys):

        def op(session):

            statement = select(self.model).where(
                self._where(keys)
            )

            record = session.scalar(statement)

            if record is None:
                return False

            session.delete(record)
            session.flush()

            return True

        return self._run("delete", op)


# STAFF ROLE DAO
class StaffRoleDAOImpl(BridgeDAOImpl):

    def __init__(self, sf):

        super().__init__(
            sf,
            StaffRole,
            ["staff_id", "role_id"]
        )


# SERVICE PROVIDER DAO
class ServiceProviderDAOImpl(BridgeDAOImpl):

    def __init__(self, sf):

        super().__init__(
            sf,
            ServiceProvider,
            ["service_id", "staff_id"]
        )


# DAO REGISTRY
def build_dao_registry(sf):

    return {

        "User Admin": UserDAOImpl(sf),

        "Patients": PatientDAOImpl(sf),

        "Staff": StaffDAOImpl(sf),

        "Services": ServiceDAOImpl(sf),

        "Appointments": AppointmentDAOImpl(sf),

        "Roles": RoleDAOImpl(sf),

        "Staff Roles": StaffRoleDAOImpl(sf),

        "Service Providers": ServiceProviderDAOImpl(sf)
    }


from sqlalchemy import select, func, and_
from app.dao.dashboard_dao import DashboardDAO
from app.models.models import (
    Patient, Staff, Service, Appointment
)


class DashboardDAOImpl(DashboardDAO):

    def __init__(self, sf):
        self.sf = sf

    def get_summary(self):
        with self.sf() as session:

            total_patients = session.scalar(
                select(func.count()).select_from(Patient)
            )

            total_staff = session.scalar(
                select(func.count()).select_from(Staff)
                .where(Staff.is_active == True)
            )

            total_services = session.scalar(
                select(func.count()).select_from(Service)
                .where(Service.is_active == True)
            )

            total_appointments = session.scalar(
                select(func.count()).select_from(Appointment)
            )

            return {
                "patients": total_patients or 0,
                "staff": total_staff or 0,
                "services": total_services or 0,
                "appointments": total_appointments or 0
            }

    def get_appointments_by_status(self):
        with self.sf() as session:

            statement = (
                select(
                    Appointment.status,
                    func.count(Appointment.appointment_id)
                )
                .group_by(Appointment.status)
                .order_by(func.count(Appointment.appointment_id).desc())
            )

            results = session.execute(statement).all()

            return [
                {"status": status, "total": total}
                for status, total in results
            ]

    def get_appointments_by_service(self):
        with self.sf() as session:

            statement = (
                select(
                    Service.name,
                    func.count(Appointment.appointment_id).label(
                        "total_appointments"
                    )
                )
                .outerjoin(
                    Appointment,
                    Service.service_id == Appointment.service_id
                )
                .group_by(Service.service_id, Service.name)
                .order_by(
                    func.count(Appointment.appointment_id).desc()
                )
            )

            results = session.execute(statement).all()

            return [
                {"service": name, "total": total}
                for name, total in results
            ]

    def get_busy_services(self):
        with self.sf() as session:

            statement = (
                select(
                    Service.name,
                    func.count(Appointment.appointment_id).label(
                        "total_appointments"
                    )
                )
                .join(
                    Appointment,
                    Service.service_id == Appointment.service_id
                )
                .group_by(Service.service_id, Service.name)
                .having(
                    func.count(Appointment.appointment_id) > 5
                )
                .order_by(
                    func.count(Appointment.appointment_id).desc()
                )
            )

            results = session.execute(statement).all()

            return [
                {"service": name, "total": total}
                for name, total in results
            ]

    def get_upcoming_appointments(self, limit=10):
        from datetime import date

        with self.sf() as session:

            statement = (
                select(
                    Appointment.appointment_id,
                    Appointment.appointment_date,
                    Appointment.status,
                    Patient.first_name,
                    Patient.last_name,
                    Staff.first_name.label("staff_first_name"),
                    Staff.last_name.label("staff_last_name"),
                    Service.name.label("service_name")
                )
                .join(
                    Patient,
                    Appointment.patient_id == Patient.patient_id
                )
                .join(
                    Staff,
                    Appointment.staff_id == Staff.staff_id
                )
                .join(
                    Service,
                    Appointment.service_id == Service.service_id
                )
                .where(
                    Appointment.appointment_date >= date.today(),
                    Appointment.status.in_(
                        ["Scheduled", "Confirmed"]
                    )
                )
                .order_by(Appointment.appointment_date.asc())
                .limit(limit)
            )

            results = session.execute(statement).all()

            return [
                {
                    "appointment_id": row.appointment_id,
                    "date": row.appointment_date,
                    "status": row.status,
                    "patient": f"{row.first_name} {row.last_name}",
                    "staff": (
                        f"{row.staff_first_name} "
                        f"{row.staff_last_name}"
                    ),
                    "service": row.service_name
                }
                for row in results
            ]

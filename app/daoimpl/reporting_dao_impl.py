from sqlalchemy import case, desc, func, or_, select, text

from app.daoimpl.base_dao_impl import BaseDAOImpl
from app.models.models import (
    Appointment,
    Patient,
    Role,
    Service,
    ServiceProvider,
    Staff,
    StaffRole,
)

ACTIVE_APPOINTMENT_STATUSES = ("Scheduled", "Confirmed", "Completed")


class ReportingDAOImpl(BaseDAOImpl):
    """Dedicated read/analytics DAO providing multi-table JOIN, aggregate, and GROUP BY/HAVING queries."""

    def __init__(self, sf):
        super().__init__(sf, Appointment, "appointment_id")

    def get_detailed_appointments(
        self,
        search_text: str = "",
        status: str | None = None,
        staff_id: str | None = None,
        patient_id: str | None = None,
        date_from=None,
        date_to=None,
        sort_by: str = "date_desc",
    ):
        """Return joined appointment rows with patient, staff, and service details."""
        def op(session):
            stmt = (
                select(
                    Appointment.appointment_id,
                    Appointment.appointment_date,
                    Appointment.appointment_time,
                    Appointment.status,
                    Patient.patient_id,
                    Patient.first_name.label("patient_first_name"),
                    Patient.last_name.label("patient_last_name"),
                    Staff.staff_id,
                    Staff.first_name.label("staff_first_name"),
                    Staff.last_name.label("staff_last_name"),
                    Service.service_id,
                    Service.name.label("service_name"),
                    Service.fee,
                    Appointment.reason_for_visit,
                    Appointment.outcome,
                    Appointment.administrative_notes,
                    Appointment.follow_up_required,
                    Appointment.previous_appointment_id,
                    Appointment.next_appointment_date,
                )
                .join(Patient, Appointment.patient_id == Patient.patient_id)
                .join(Staff, Appointment.staff_id == Staff.staff_id)
                .join(Service, Appointment.service_id == Service.service_id)
            )

            if search_text:
                pattern = f"%{search_text.strip()}%"
                stmt = stmt.where(
                    or_(
                        Appointment.appointment_id.ilike(pattern),
                        Patient.patient_id.ilike(pattern),
                        Patient.first_name.ilike(pattern),
                        Patient.last_name.ilike(pattern),
                        Staff.first_name.ilike(pattern),
                        Staff.last_name.ilike(pattern),
                        Service.name.ilike(pattern),
                        Appointment.reason_for_visit.ilike(pattern),
                        Appointment.outcome.ilike(pattern),
                    )
                )
            if status and status != "All":
                stmt = stmt.where(Appointment.status == status)
            if staff_id:
                stmt = stmt.where(Appointment.staff_id == staff_id)
            if patient_id:
                stmt = stmt.where(Appointment.patient_id == patient_id)
            if date_from is not None:
                stmt = stmt.where(Appointment.appointment_date >= date_from)
            if date_to is not None:
                stmt = stmt.where(Appointment.appointment_date <= date_to)

            order_map = {
                "date_desc": (desc(Appointment.appointment_date), desc(Appointment.appointment_time)),
                "date_asc": (Appointment.appointment_date.asc(), Appointment.appointment_time.asc()),
                "patient_asc": (Patient.last_name.asc(), Patient.first_name.asc()),
                "fee_desc": (desc(Service.fee), desc(Appointment.appointment_date)),
            }
            stmt = stmt.order_by(*order_map.get(sort_by, order_map["date_desc"]))
            return session.execute(stmt).mappings().all()

        return self._run("read", op)

    def get_clinic_kpis(self):
        """Aggregate COUNT, SUM, AVG, MIN, MAX clinic summary across appointments and services."""
        def op(session):
            apt_stmt = (
                select(
                    func.count(Appointment.appointment_id).label("total_appointments"),
                    func.sum(
                        case((Appointment.status == "Completed", 1), else_=0)
                    ).label("completed_appointments"),
                    func.sum(
                        case((Appointment.status.in_(("Scheduled", "Confirmed")), 1), else_=0)
                    ).label("upcoming_appointments"),
                    func.sum(
                        case((Appointment.status.in_(("Cancelled", "No-show")), 1), else_=0)
                    ).label("missed_or_cancelled"),
                    func.sum(
                        case((Appointment.follow_up_required.is_(True), 1), else_=0)
                    ).label("follow_ups_required"),
                    func.coalesce(
                        func.sum(case((Appointment.status == "Completed", Service.fee), else_=0.0)),
                        0.0,
                    ).label("completed_revenue"),
                    func.coalesce(func.avg(Service.fee), 0.0).label("avg_booked_fee"),
                    func.coalesce(func.min(Service.fee), 0.0).label("min_booked_fee"),
                    func.coalesce(func.max(Service.fee), 0.0).label("max_booked_fee"),
                )
                .select_from(Appointment)
                .join(Service, Appointment.service_id == Service.service_id)
            )
            apt_row = dict(session.execute(apt_stmt).mappings().one())
            apt_row["total_patients"] = session.scalar(select(func.count(Patient.patient_id))) or 0
            apt_row["active_staff"] = (
                session.scalar(select(func.count(Staff.staff_id)).where(Staff.is_active.is_(True)))
                or 0
            )
            apt_row["active_services"] = (
                session.scalar(select(func.count(Service.service_id)).where(Service.is_active.is_(True)))
                or 0
            )
            return apt_row

        return self._run("read", op)

    def get_staff_workload_summary(self, min_appointments: int = 0):
        """GROUP BY + HAVING query summarising appointments and fees per staff member."""
        def op(session):
            apt_count = func.count(Appointment.appointment_id)
            stmt = (
                select(
                    Staff.staff_id,
                    (Staff.first_name + " " + Staff.last_name).label("staff_name"),
                    Staff.is_active,
                    apt_count.label("total_appointments"),
                    func.coalesce(
                        func.sum(case((Appointment.status == "Completed", 1), else_=0)), 0
                    ).label("completed_count"),
                    func.coalesce(
                        func.sum(case((Appointment.status == "Completed", Service.fee), else_=0.0)),
                        0.0,
                    ).label("completed_revenue"),
                )
                .select_from(Staff)
                .outerjoin(Appointment, Staff.staff_id == Appointment.staff_id)
                .outerjoin(Service, Appointment.service_id == Service.service_id)
                .group_by(Staff.staff_id, Staff.first_name, Staff.last_name, Staff.is_active)
            )
            if min_appointments > 0:
                stmt = stmt.having(apt_count >= min_appointments)
            stmt = stmt.order_by(desc(apt_count), Staff.last_name.asc())
            return [dict(row) for row in session.execute(stmt).mappings().all()]

        return self._run("read", op)

    def get_service_utilisation_summary(self, min_appointments: int = 0):
        """GROUP BY + HAVING query summarising bookings and revenue per service."""
        def op(session):
            apt_count = func.count(Appointment.appointment_id)
            stmt = (
                select(
                    Service.service_id,
                    Service.name.label("service_name"),
                    Service.fee,
                    apt_count.label("total_bookings"),
                    func.coalesce(
                        func.sum(case((Appointment.status == "Completed", Service.fee), else_=0.0)),
                        0.0,
                    ).label("completed_revenue"),
                    func.coalesce(
                        func.sum(case((Appointment.status.in_(("Scheduled", "Confirmed")), 1), else_=0)),
                        0,
                    ).label("pending_bookings"),
                )
                .select_from(Service)
                .outerjoin(Appointment, Service.service_id == Appointment.service_id)
                .group_by(Service.service_id, Service.name, Service.fee)
            )
            if min_appointments > 0:
                stmt = stmt.having(apt_count >= min_appointments)
            stmt = stmt.order_by(desc(apt_count), Service.name.asc())
            return [dict(row) for row in session.execute(stmt).mappings().all()]

        return self._run("read", op)

    def get_status_breakdown(self):
        """GROUP BY appointment status summary."""
        def op(session):
            cnt = func.count(Appointment.appointment_id)
            stmt = (
                select(
                    Appointment.status,
                    cnt.label("count"),
                    func.coalesce(func.sum(Service.fee), 0.0).label("total_fee_value"),
                )
                .select_from(Appointment)
                .join(Service, Appointment.service_id == Service.service_id)
                .group_by(Appointment.status)
                .order_by(desc(cnt))
            )
            return [dict(row) for row in session.execute(stmt).mappings().all()]

        return self._run("read", op)

    def get_staff_roles_joined(self):
        """Fetch StaffRole rows with Staff and Role names in one JOIN query (avoids N+1)."""
        def op(session):
            stmt = (
                select(
                    StaffRole.staff_id,
                    StaffRole.role_id,
                    Staff.first_name,
                    Staff.middle_name,
                    Staff.last_name,
                    Role.role_name,
                )
                .join(Staff, StaffRole.staff_id == Staff.staff_id)
                .join(Role, StaffRole.role_id == Role.role_id)
                .order_by(StaffRole.staff_id, StaffRole.role_id)
            )
            return [dict(row) for row in session.execute(stmt).mappings().all()]

        return self._run("read", op)

    def get_service_providers_joined(self):
        """Fetch ServiceProvider rows with Service and Staff names in one JOIN query (avoids N+1)."""
        def op(session):
            stmt = (
                select(
                    ServiceProvider.service_id,
                    ServiceProvider.staff_id,
                    Service.name.label("service_name"),
                    Staff.first_name,
                    Staff.middle_name,
                    Staff.last_name,
                )
                .join(Service, ServiceProvider.service_id == Service.service_id)
                .join(Staff, ServiceProvider.staff_id == Staff.staff_id)
                .order_by(ServiceProvider.service_id, ServiceProvider.staff_id)
            )
            return [dict(row) for row in session.execute(stmt).mappings().all()]

        return self._run("read", op)

    def explain_query_plan(self, sql_query: str, params: dict | None = None):
        """Run EXPLAIN QUERY PLAN for performance verification."""
        def op(session):
            rows = session.execute(text(f"EXPLAIN QUERY PLAN {sql_query}"), params or {}).fetchall()
            return [tuple(r) for r in rows]

        return self._run("read", op)

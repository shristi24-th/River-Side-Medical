import re
from datetime import date, datetime

from app.daoimpl.reporting_dao_impl import ReportingDAOImpl
from app.service.base_service import BaseService

VALID_GENDERS = ("MALE", "FEMALE")
VALID_APPOINTMENT_STATUSES = (
    "Scheduled",
    "Confirmed",
    "Completed",
    "Cancelled",
    "No-show",
)
INACTIVE_STATUSES = ("Cancelled", "No-show")
ALLOWED_STATUS_TRANSITIONS = {
    "Scheduled": {"Scheduled", "Confirmed", "Completed", "Cancelled", "No-show"},
    "Confirmed": {"Confirmed", "Completed", "Cancelled", "No-show"},
    "Completed": {"Completed"},
    "Cancelled": {"Cancelled", "Scheduled"},
    "No-show": {"No-show", "Scheduled"},
}

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_ALLOWED_RE = re.compile(r"^[0-9+\-\s()]+$")
TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


class HealthcareService(BaseService):
    """Business logic layer enforcing validation, domain rules, conflict checks, and reporting."""

    def __init__(self, dao_registry, reporting_dao=None):
        self.daos = dao_registry
        if reporting_dao is not None:
            self.reporting_dao = reporting_dao
        else:
            first_dao = next(iter(dao_registry.values()))
            self.reporting_dao = ReportingDAOImpl(first_dao.sf)

    def _dao(self, entity_name):
        if entity_name not in self.daos:
            raise ValueError(f"Unknown entity: {entity_name}")
        return self.daos[entity_name]

    # -------------------------------------------------
    # GENERIC CRUD WITH BUSINESS VALIDATION
    # -------------------------------------------------

    def create(self, entity_name, data):
        cleaned = self._clean_strings(data)
        self._validate_for_create(entity_name, cleaned)
        return self._dao(entity_name).create(cleaned)

    def get_all(self, entity_name):
        return self._dao(entity_name).get_all()

    def get_by_id(self, entity_name, record_id):
        return self._dao(entity_name).get_by_id(record_id)

    def update(self, entity_name, record_id, data):
        cleaned = self._clean_strings(data)
        self._validate_for_update(entity_name, record_id, cleaned)
        return self._dao(entity_name).update(record_id, cleaned)

    def delete(self, entity_name, record_id):
        return self._dao(entity_name).delete(record_id)

    # -------------------------------------------------
    # SEARCH, HISTORY & REPORTING OPERATIONS
    # -------------------------------------------------

    def search_entities(self, entity_name, query_text: str):
        query = (query_text or "").strip()
        if not query:
            return self.get_all(entity_name)

        dao = self._dao(entity_name)
        if hasattr(dao, "search"):
            return dao.search(query)

        q_lower = query.lower()
        records = self.get_all(entity_name)
        results = []
        for rec in records:
            if any(
                q_lower in str(getattr(rec, col.name, "") or "").lower()
                for col in rec.__table__.columns
            ):
                results.append(rec)
        return results

    def get_bridge_rows(self, entity_name):
        if entity_name == "Staff Roles":
            return self.reporting_dao.get_staff_roles_joined()
        if entity_name == "Service Providers":
            return self.reporting_dao.get_service_providers_joined()
        raise ValueError(f"{entity_name} is not a bridge entity.")

    def get_detailed_appointments(self, **filters):
        return self.reporting_dao.get_detailed_appointments(**filters)

    def get_patient_history(self, patient_id: str):
        patient = self.get_by_id("Patients", patient_id)
        if patient is None:
            raise ValueError(f"Patient '{patient_id}' was not found.")
        appointments = self.reporting_dao.get_detailed_appointments(
            patient_id=patient_id,
            sort_by="date_desc",
        )
        return {"patient": patient, "appointments": appointments}

    def get_clinic_kpis(self):
        return self.reporting_dao.get_clinic_kpis()

    def get_staff_workload_summary(self, min_appointments: int = 0):
        return self.reporting_dao.get_staff_workload_summary(min_appointments)

    def get_service_utilisation_summary(self, min_appointments: int = 0):
        return self.reporting_dao.get_service_utilisation_summary(min_appointments)

    def get_status_breakdown(self):
        return self.reporting_dao.get_status_breakdown()

    def explain_query_plan(self, sql_query: str, params: dict | None = None):
        return self.reporting_dao.explain_query_plan(sql_query, params)

    # -------------------------------------------------
    # VALIDATION HELPERS
    # -------------------------------------------------

    @staticmethod
    def _clean_strings(data: dict) -> dict:
        cleaned = {}
        for key, value in data.items():
            if isinstance(value, str):
                cleaned[key] = value.strip()
            else:
                cleaned[key] = value
        return cleaned

    @staticmethod
    def _require_non_empty(data: dict, field: str, label: str | None = None):
        val = data.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            name = label or field.replace("_", " ").title()
            raise ValueError(f"{name} is required.")

    @staticmethod
    def _validate_email(email: str):
        if not email or not EMAIL_RE.match(email):
            raise ValueError("Please enter a valid email address (e.g. name@example.com).")

    @staticmethod
    def _validate_phone(phone: str):
        digits = re.sub(r"\D", "", phone or "")
        if not phone or not PHONE_ALLOWED_RE.match(phone) or len(digits) < 7:
            raise ValueError("Please enter a valid phone number with at least 7 digits.")

    @staticmethod
    def _validate_person_fields(data: dict, is_create: bool):
        if is_create or "first_name" in data:
            HealthcareService._require_non_empty(data, "first_name")
        if is_create or "last_name" in data:
            HealthcareService._require_non_empty(data, "last_name")
        if is_create or "email" in data:
            HealthcareService._validate_email(data.get("email", ""))
        if is_create or "phone" in data:
            HealthcareService._validate_phone(data.get("phone", ""))

        if "gender" in data and data["gender"] is not None:
            gender = str(data["gender"]).upper()
            if gender not in VALID_GENDERS:
                raise ValueError("Gender must be MALE or FEMALE.")
            data["gender"] = gender

        dob = data.get("date_of_birth")
        if isinstance(dob, datetime):
            dob = dob.date()
        if dob is not None and dob > date.today():
            raise ValueError("Date of birth cannot be in the future.")

    def _validate_for_create(self, entity_name: str, data: dict):
        pk_map = {
            "Patients": "patient_id",
            "Staff": "staff_id",
            "Services": "service_id",
            "Roles": "role_id",
            "Appointments": "appointment_id",
        }

        if entity_name in pk_map:
            pk_field = pk_map[entity_name]
            self._require_non_empty(data, pk_field)
            if self.get_by_id(entity_name, data[pk_field]) is not None:
                raise ValueError(
                    f"{entity_name[:-1] if entity_name.endswith('s') else entity_name} "
                    f"ID '{data[pk_field]}' already exists."
                )

        if entity_name in ("Patients", "Staff"):
            self._validate_person_fields(data, is_create=True)
        elif entity_name == "Services":
            self._require_non_empty(data, "name")
            fee = data.get("fee")
            if fee is None or float(fee) < 0:
                raise ValueError("Service fee must be zero or a positive number.")
        elif entity_name == "Roles":
            self._require_non_empty(data, "role_name")
        elif entity_name == "Staff Roles":
            self._validate_bridge_create(
                "Staff Roles",
                data,
                [("Staff", "staff_id"), ("Roles", "role_id")],
            )
        elif entity_name == "Service Providers":
            self._validate_bridge_create(
                "Service Providers",
                data,
                [("Services", "service_id"), ("Staff", "staff_id")],
            )
        elif entity_name == "Appointments":
            self._validate_appointment(data, existing=None)

    def _validate_for_update(self, entity_name: str, record_id, data: dict):
        if entity_name in ("Patients", "Staff"):
            self._validate_person_fields(data, is_create=False)
        elif entity_name == "Services":
            if "name" in data:
                self._require_non_empty(data, "name")
            if "fee" in data and (data["fee"] is None or float(data["fee"]) < 0):
                raise ValueError("Service fee must be zero or a positive number.")
        elif entity_name == "Roles":
            if "role_name" in data:
                self._require_non_empty(data, "role_name")
        elif entity_name == "Appointments":
            existing = self.get_by_id("Appointments", record_id)
            if existing is None:
                return
            merged = {
                "appointment_id": existing.appointment_id,
                "patient_id": data.get("patient_id", existing.patient_id),
                "staff_id": data.get("staff_id", existing.staff_id),
                "service_id": data.get("service_id", existing.service_id),
                "appointment_date": data.get("appointment_date", existing.appointment_date),
                "appointment_time": data.get("appointment_time", existing.appointment_time),
                "status": data.get("status", existing.status),
                "reason_for_visit": data.get("reason_for_visit", existing.reason_for_visit),
                "previous_appointment_id": data.get(
                    "previous_appointment_id", existing.previous_appointment_id
                ),
                "follow_up_required": data.get("follow_up_required", existing.follow_up_required),
                "next_appointment_date": data.get(
                    "next_appointment_date", existing.next_appointment_date
                ),
            }
            self._validate_appointment(merged, existing=existing)
            if "appointment_time" not in data:
                data["appointment_time"] = merged["appointment_time"]

    def _validate_bridge_create(self, entity_name: str, data: dict, fk_checks: list):
        for target_entity, key in fk_checks:
            self._require_non_empty(data, key)
            if self.get_by_id(target_entity, data[key]) is None:
                raise ValueError(f"Referenced {target_entity} '{data[key]}' does not exist.")

        if self.get_by_id(entity_name, data) is not None:
            raise ValueError(f"This {entity_name[:-1]} assignment already exists.")

    def _validate_appointment(self, data: dict, existing):
        patient_id = data.get("patient_id")
        staff_id = data.get("staff_id")
        service_id = data.get("service_id")

        self._require_non_empty(data, "patient_id")
        self._require_non_empty(data, "staff_id")
        self._require_non_empty(data, "service_id")
        self._require_non_empty(data, "reason_for_visit")

        if data.get("appointment_date") is None:
            raise ValueError("Appointment Date is required.")

        apt_time = data.get("appointment_time") or "09:00"
        if not TIME_RE.match(str(apt_time)):
            raise ValueError("Appointment Time must use 24-hour HH:MM format (e.g. 09:30).")
        data["appointment_time"] = str(apt_time)

        status = data.get("status") or "Scheduled"
        if status not in VALID_APPOINTMENT_STATUSES:
            raise ValueError(
                f"Status must be one of: {', '.join(VALID_APPOINTMENT_STATUSES)}."
            )
        data["status"] = status

        if existing is not None:
            allowed = ALLOWED_STATUS_TRANSITIONS.get(existing.status, set(VALID_APPOINTMENT_STATUSES))
            if status not in allowed:
                raise ValueError(
                    f"Cannot change appointment status from '{existing.status}' to '{status}'."
                )

        patient = self.get_by_id("Patients", patient_id)
        if patient is None:
            raise ValueError(f"Patient '{patient_id}' does not exist.")

        staff = self.get_by_id("Staff", staff_id)
        if staff is None:
            raise ValueError(f"Staff member '{staff_id}' does not exist.")
        if not staff.is_active and (
            existing is None or existing.staff_id != staff_id or status not in INACTIVE_STATUSES
        ):
            raise ValueError(f"Staff member '{staff_id}' is inactive and cannot be scheduled.")

        service = self.get_by_id("Services", service_id)
        if service is None:
            raise ValueError(f"Service '{service_id}' does not exist.")
        if not service.is_active and (
            existing is None or existing.service_id != service_id or status not in INACTIVE_STATUSES
        ):
            raise ValueError(f"Service '{service_id}' is inactive and cannot be scheduled.")

        provider_link = self.get_by_id(
            "Service Providers",
            {"service_id": service_id, "staff_id": staff_id},
        )
        if provider_link is None:
            raise ValueError(
                f"Staff '{staff_id}' is not assigned as a provider for service '{service_id}'."
            )

        prev_id = data.get("previous_appointment_id")
        if prev_id:
            if prev_id == data.get("appointment_id"):
                raise ValueError("Previous Appointment ID cannot reference the same appointment.")
            prev_apt = self.get_by_id("Appointments", prev_id)
            if prev_apt is None:
                raise ValueError(f"Previous appointment '{prev_id}' does not exist.")
            if prev_apt.patient_id != patient_id:
                raise ValueError(
                    f"Previous appointment '{prev_id}' belongs to a different patient."
                )

        next_dt = data.get("next_appointment_date")
        apt_date = data["appointment_date"]
        if isinstance(next_dt, datetime):
            if next_dt.date() < apt_date:
                raise ValueError(
                    "Next Appointment Date cannot be earlier than Appointment Date."
                )

        if status not in INACTIVE_STATUSES:
            conflicts = self._dao("Appointments").find_conflicts(
                staff_id=staff_id,
                patient_id=patient_id,
                appointment_date=apt_date,
                appointment_time=apt_time,
                exclude_appointment_id=existing.appointment_id if existing else None,
            )
            for conflict in conflicts:
                if conflict.staff_id == staff_id:
                    raise ValueError(
                        f"Scheduling conflict: Staff '{staff_id}' already has appointment "
                        f"'{conflict.appointment_id}' on {apt_date} at {apt_time}."
                    )
                if conflict.patient_id == patient_id:
                    raise ValueError(
                        f"Scheduling conflict: Patient '{patient_id}' already has appointment "
                        f"'{conflict.appointment_id}' on {apt_date} at {apt_time}."
                    )

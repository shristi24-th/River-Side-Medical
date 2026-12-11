from datetime import date, datetime, timedelta
from unittest.mock import patch

import pytest
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker

from app.daoimpl.sepecific_dao_impl import build_dao_registry
from app.database import create_sqlite_engine, init_db
from app.gui.main_window import HealthcareApp
from app.models.models import Appointment, Patient, Role, Service, ServiceProvider, Staff, StaffRole, User
from app.serviceimpl.auth_service_impl import AuthService
from app.serviceimpl.healthcare_service_impl import HealthcareService
from app.utils.password_utils import hash_password, verify_password


@pytest.fixture()
def db_context(tmp_path):
    """Create an isolated synthetic SQLite database per test."""
    db_file = tmp_path / "test_riverside.sqlite"
    engine = create_sqlite_engine(db_file)
    init_db(engine)
    sf = sessionmaker(bind=engine, expire_on_commit=False)

    daos = build_dao_registry(sf)
    service = HealthcareService(daos)

    # Seed minimal synthetic reference data directly via session
    with sf() as session:
        session.add_all([
            Patient(
                patient_id="PAT001",
                first_name="John",
                last_name="Smith",
                date_of_birth=date(1990, 5, 12),
                gender="MALE",
                phone="0812345001",
                email="john.smith@example.com",
                address="Twickenham",
            ),
            Patient(
                patient_id="PAT002",
                first_name="Emma",
                last_name="Wilson",
                date_of_birth=date(1985, 8, 23),
                gender="FEMALE",
                phone="0812345002",
                email="emma.wilson@example.com",
                address="Richmond",
            ),
            Staff(
                staff_id="STF001",
                first_name="James",
                last_name="Wilson",
                email="james.wilson@riverside.example",
                phone="0891111001",
                gender="MALE",
                is_active=True,
            ),
            Staff(
                staff_id="STF002",
                first_name="Sarah",
                last_name="Inactive",
                email="sarah.inactive@riverside.example",
                phone="0891111002",
                gender="FEMALE",
                is_active=False,
            ),
            Role(role_id="ROL001", role_name="Physician", description="Doctor"),
            Service(
                service_id="SER001",
                name="General Consultation",
                description="Standard checkup",
                fee=500.0,
                is_active=True,
            ),
            Service(
                service_id="SER002",
                name="Cardiology Consultation",
                description="Heart assessment",
                fee=1200.0,
                is_active=True,
            ),
            Service(
                service_id="SER003",
                name="Archived Service",
                description="No longer offered",
                fee=300.0,
                is_active=False,
            ),
            User(
                user_admin_id="UA001",
                first_name="Admin",
                last_name="User",
                username="admin",
                password_hash=hash_password("admin123"),
                email="admin@riverside.example",
            ),
        ])
        session.flush()
        session.add(StaffRole(staff_id="STF001", role_id="ROL001"))
        session.add(ServiceProvider(service_id="SER001", staff_id="STF001"))
        session.add(ServiceProvider(service_id="SER002", staff_id="STF001"))
        session.add(
            Appointment(
                appointment_id="APT001",
                patient_id="PAT001",
                staff_id="STF001",
                service_id="SER002",
                appointment_date=date(2026, 11, 20),
                appointment_time="09:00",
                status="Completed",
                reason_for_visit="Chest pain",
                outcome="Cardiology follow-up advised",
                administrative_notes="ECG filed",
                follow_up_required=True,
            )
        )
        session.add(
            Appointment(
                appointment_id="APT002",
                patient_id="PAT002",
                staff_id="STF001",
                service_id="SER001",
                appointment_date=date(2026, 12, 10),
                appointment_time="10:30",
                status="Scheduled",
                reason_for_visit="Annual review",
                administrative_notes="Morning slot",
                follow_up_required=False,
            )
        )
        session.commit()

    yield {"engine": engine, "sf": sf, "daos": daos, "service": service}
    engine.dispose()


# ------------------------------------------------------------------
# LAYER 1: DATABASE CONSTRAINTS & INDEXES
# ------------------------------------------------------------------


def test_layer1_indexes_and_explain_query_plan(db_context):
    engine = db_context["engine"]
    svc = db_context["service"]

    with engine.connect() as conn:
        indexes = {
            row[1] for row in conn.execute(text("PRAGMA index_list(appointments)")).fetchall()
        }
        assert "idx_appointments_patient" in indexes
        assert "idx_appointments_staff_date_time" in indexes
        assert "idx_appointments_service" in indexes
        assert "idx_appointments_date_status" in indexes

    plan = svc.explain_query_plan(
        "SELECT appointment_id FROM appointments WHERE patient_id = :pid",
        {"pid": "PAT001"},
    )
    plan_text = " ".join(str(part) for row in plan for part in row)
    assert "idx_appointments_patient" in plan_text


def test_layer1_database_constraints_enforced(db_context):
    daos = db_context["daos"]

    # Foreign key enforcement
    with pytest.raises(ValueError, match="referenced records does not exist"):
        daos["Appointments"].create({
            "appointment_id": "APT_BAD_FK",
            "patient_id": "NO_SUCH_PAT",
            "staff_id": "STF001",
            "service_id": "SER001",
            "appointment_date": date(2026, 12, 15),
            "appointment_time": "11:00",
            "status": "Scheduled",
            "reason_for_visit": "Test",
        })

    # CHECK constraint on negative fee
    with pytest.raises(ValueError):
        daos["Services"].create({
            "service_id": "SER_NEG",
            "name": "Invalid Fee Service",
            "fee": -10.0,
        })

    # CHECK constraint on invalid appointment status
    with pytest.raises(ValueError, match="A value is not allowed"):
        daos["Appointments"].create({
            "appointment_id": "APT_BAD_STATUS",
            "patient_id": "PAT001",
            "staff_id": "STF001",
            "service_id": "SER001",
            "appointment_date": date(2026, 12, 15),
            "appointment_time": "11:00",
            "status": "InvalidStatus",
            "reason_for_visit": "Test",
        })

    # Delete referenced parent row blocked by FK
    with pytest.raises(ValueError, match="cannot be deleted because other records refer to it"):
        daos["Patients"].delete("PAT001")

    # Bridge duplicate composite PK rejected & update unsupported
    with pytest.raises(ValueError, match="already exists"):
        daos["Staff Roles"].create({"staff_id": "STF001", "role_id": "ROL001"})
    with pytest.raises(NotImplementedError):
        daos["Staff Roles"].update({"staff_id": "STF001", "role_id": "ROL001"}, {})


def test_layer2_transaction_rollback_and_crud_lifecycle(db_context):
    daos = db_context["daos"]
    svc = db_context["service"]

    # Forced failure mid-transaction rolls back uncommitted insert
    patient_dao = daos["Patients"]
    def failing_op(session):
        session.add(Patient(
            patient_id="PAT_ROLLBACK",
            first_name="Temp",
            last_name="User",
            phone="0899998888",
            email="temp.rollback@example.com",
        ))
        session.flush()
        raise RuntimeError("Simulated mid-operation failure")

    with pytest.raises(RuntimeError, match="Simulated mid-operation failure"):
        patient_dao._run("create", failing_op)
    assert svc.get_by_id("Patients", "PAT_ROLLBACK") is None

    # Create, update, SQL-injection safe search, and delete unreferenced patient
    created = svc.create("Patients", {
        "patient_id": "PAT_TEMP",
        "first_name": "'; DROP TABLE patients; --",
        "last_name": "SafeTest",
        "phone": "0899997777",
        "email": "safe.test@example.com",
    })
    assert created.patient_id == "PAT_TEMP"
    assert len(svc.get_all("Patients")) == 3

    updated = svc.update("Patients", "PAT_TEMP", {"address": "London"})
    assert updated.address == "London"
    assert svc.delete("Patients", "PAT_TEMP") is True
    assert svc.get_by_id("Patients", "PAT_TEMP") is None


# ------------------------------------------------------------------
# LAYER 2: DATA ACCESS & ADVANCED SQL QUERIES
# ------------------------------------------------------------------


def test_layer2_reporting_queries(db_context):
    svc = db_context["service"]

    # Multi-table JOIN + filter + ORDER BY
    joined = svc.get_detailed_appointments(status="Completed", sort_by="fee_desc")
    assert len(joined) == 1
    assert joined[0]["appointment_id"] == "APT001"
    assert joined[0]["service_name"] == "Cardiology Consultation"
    assert joined[0]["patient_first_name"] == "John"

    # Aggregate KPIs (COUNT, SUM, AVG, MIN, MAX)
    kpis = svc.get_clinic_kpis()
    assert kpis["total_patients"] == 2
    assert kpis["total_appointments"] == 2
    assert kpis["completed_appointments"] == 1
    assert kpis["completed_revenue"] == pytest.approx(1200.0)
    assert kpis["min_booked_fee"] == pytest.approx(500.0)
    assert kpis["max_booked_fee"] == pytest.approx(1200.0)
    assert kpis["avg_booked_fee"] == pytest.approx(850.0)

    # GROUP BY + HAVING
    workload_all = svc.get_staff_workload_summary(min_appointments=0)
    assert len(workload_all) == 2
    workload_active_only = svc.get_staff_workload_summary(min_appointments=2)
    assert len(workload_active_only) == 1
    assert workload_active_only[0]["staff_id"] == "STF001"

    svc_util = svc.get_service_utilisation_summary(min_appointments=1)
    assert len(svc_util) == 2

    status_rows = svc.get_status_breakdown()
    assert {r["status"] for r in status_rows} == {"Completed", "Scheduled"}

    # N+1-free joined bridge query
    sr_rows = svc.get_bridge_rows("Staff Roles")
    assert len(sr_rows) == 1
    assert sr_rows[0]["role_name"] == "Physician"


# ------------------------------------------------------------------
# LAYER 3: BUSINESS LOGIC, VALIDATION & CONFLICT CHECKS
# ------------------------------------------------------------------


def test_layer3_input_and_duplicate_validation(db_context):
    svc = db_context["service"]

    # Duplicate primary key
    with pytest.raises(ValueError, match="already exists"):
        svc.create("Patients", {
            "patient_id": "PAT001",
            "first_name": "Dup",
            "last_name": "User",
            "phone": "0899991111",
            "email": "dup@example.com",
        })

    # Invalid email
    with pytest.raises(ValueError, match="valid email"):
        svc.create("Patients", {
            "patient_id": "PAT900",
            "first_name": "Bad",
            "last_name": "Email",
            "phone": "0899991112",
            "email": "not-an-email",
        })

    # Future date of birth
    with pytest.raises(ValueError, match="future"):
        svc.create("Patients", {
            "patient_id": "PAT901",
            "first_name": "Future",
            "last_name": "Dob",
            "phone": "0899991113",
            "email": "future@example.com",
            "date_of_birth": date.today() + timedelta(days=5),
        })


def test_layer3_appointment_business_rules_and_conflicts(db_context):
    svc = db_context["service"]

    # Inactive staff rejected
    with pytest.raises(ValueError, match="inactive"):
        svc.create("Appointments", {
            "appointment_id": "APT_INACT_STF",
            "patient_id": "PAT001",
            "staff_id": "STF002",
            "service_id": "SER001",
            "appointment_date": date(2026, 12, 18),
            "appointment_time": "10:00",
            "reason_for_visit": "Check",
        })

    # Inactive service rejected
    with pytest.raises(ValueError, match="inactive"):
        svc.create("Appointments", {
            "appointment_id": "APT_INACT_SVC",
            "patient_id": "PAT001",
            "staff_id": "STF001",
            "service_id": "SER003",
            "appointment_date": date(2026, 12, 18),
            "appointment_time": "10:00",
            "reason_for_visit": "Check",
        })

    # Staff scheduling conflict (STF001 already booked 2026-12-10 10:30 for APT002)
    with pytest.raises(ValueError, match="Scheduling conflict: Staff"):
        svc.create("Appointments", {
            "appointment_id": "APT_CONFLICT_STF",
            "patient_id": "PAT001",
            "staff_id": "STF001",
            "service_id": "SER001",
            "appointment_date": date(2026, 12, 10),
            "appointment_time": "10:30",
            "reason_for_visit": "Double-book test",
        })

    # Cross-patient previous_appointment_id rejected
    with pytest.raises(ValueError, match="different patient"):
        svc.create("Appointments", {
            "appointment_id": "APT_BAD_PREV",
            "patient_id": "PAT002",
            "staff_id": "STF001",
            "service_id": "SER001",
            "appointment_date": date(2026, 12, 19),
            "appointment_time": "11:00",
            "reason_for_visit": "Follow-up",
            "previous_appointment_id": "APT001",
        })

    # Valid follow-up appointment succeeds
    created = svc.create("Appointments", {
        "appointment_id": "APT003",
        "patient_id": "PAT001",
        "staff_id": "STF001",
        "service_id": "SER002",
        "appointment_date": date(2026, 12, 19),
        "appointment_time": "11:00",
        "status": "Scheduled",
        "reason_for_visit": "Cardiology follow-up",
        "previous_appointment_id": "APT001",
    })
    assert created.appointment_id == "APT003"

    # Disallowed transition Completed -> Scheduled on APT001
    with pytest.raises(ValueError, match="Cannot change appointment status"):
        svc.update("Appointments", "APT001", {"status": "Scheduled"})

    # Cancelling APT003 frees the slot for rebooking
    svc.update("Appointments", "APT003", {"status": "Cancelled"})
    rebooked = svc.create("Appointments", {
        "appointment_id": "APT004",
        "patient_id": "PAT002",
        "staff_id": "STF001",
        "service_id": "SER001",
        "appointment_date": date(2026, 12, 19),
        "appointment_time": "11:00",
        "status": "Scheduled",
        "reason_for_visit": "Rebooked freed slot",
    })
    assert rebooked.appointment_id == "APT004"


def test_layer3_auth_and_password_hashing(db_context):
    auth = AuthService(db_context["daos"]["User Admin"])

    user = auth.login("admin", "admin123")
    assert user is not None and user.username == "admin"
    assert auth.login("admin", "wrong") is None
    assert auth.login("nobody", "admin123") is None
    with pytest.raises(ValueError):
        auth.login("", "")


# ------------------------------------------------------------------
# LAYER 4: PRESENTATION LAYER INTEGRATION
# ------------------------------------------------------------------


def test_layer4_gui_tabs_crud_history_and_reports(db_context):
    svc = db_context["service"]
    app = HealthcareApp(svc)
    app.update()

    try:
        tabs = {app.notebook.tab(t, "text"): app.nametowidget(t) for t in app.notebook.tabs()}
        assert set(tabs.keys()) == {
            "Patients",
            "Staff",
            "Services",
            "Appointments",
            "Roles",
            "Staff Roles",
            "Service Providers",
            "Appointment History",
            "Summaries & Reports",
        }

        def fail_dialog(title, msg):
            raise AssertionError(f"Unexpected dialog [{title}]: {msg}")

        with patch("app.gui.crud_frame.messagebox.showinfo"), \
             patch("app.gui.crud_frame.messagebox.showerror", side_effect=fail_dialog), \
             patch("app.gui.crud_frame.messagebox.showwarning", side_effect=fail_dialog), \
             patch("app.gui.crud_frame.messagebox.askyesno", return_value=True):
            # Create patient via GUI
            pf = tabs["Patients"]
            pf.entries["patient_id"].insert(0, "PAT099")
            pf.entries["first_name"].insert(0, "Alice")
            pf.entries["last_name"].insert(0, "Tester")
            pf.entries["phone"].insert(0, "0899990099")
            pf.entries["email"].insert(0, "alice.tester@example.com")
            pf.entries["gender"].set("FEMALE")
            pf.create_record()
            assert svc.get_by_id("Patients", "PAT099") is not None

            # Search patient via GUI search bar
            pf.search_var.set("Alice")
            pf.refresh()
            assert len(pf.tree.get_children()) == 1
            pf.reset_search()

            # Create & update appointment via GUI
            af = tabs["Appointments"]
            af.refresh()
            pat_label = next(k for k, v in af.dropdown_maps["patient_id"].items() if v == "PAT099")
            stf_label = next(k for k, v in af.dropdown_maps["staff_id"].items() if v == "STF001")
            ser_label = next(k for k, v in af.dropdown_maps["service_id"].items() if v == "SER001")

            af.entries["appointment_id"].insert(0, "APT099")
            af.entries["patient_id"].set(pat_label)
            af.entries["staff_id"].set(stf_label)
            af.entries["service_id"].set(ser_label)
            af.entries["appointment_time"].set("16:00")
            af.entries["reason_for_visit"].insert(0, "GUI E2E check")
            af.create_record()

            # Refresh History & Reports tabs
            hf = tabs["Appointment History"]
            hf.refresh()
            assert "APT099" in hf.tree.get_children()
            hf.tree.selection_set("APT099")
            hf._on_select_row(None)

            rf = tabs["Summaries & Reports"]
            rf.refresh()
            assert int(rf.kpi_vars["total_appointments"].get()) == 3
    finally:
        app.destroy()


def test_sql_scripts_execute_cleanly():
    """Verify riverside_medical.sql builds from scratch and reporting_queries.sql runs cleanly."""
    import sqlite3
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    schema_sql = (root / "riverside_medical.sql").read_text(encoding="utf-8")
    queries_sql = (root / "reporting_queries.sql").read_text(encoding="utf-8")

    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(schema_sql)
        patient_count = conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
        apt_count = conn.execute("SELECT COUNT(*) FROM appointments").fetchone()[0]
        assert patient_count == 7
        assert apt_count == 7

        statements = []
        for raw_stmt in queries_sql.split(";"):
            lines = [ln for ln in raw_stmt.splitlines() if ln.strip() and not ln.strip().startswith("--")]
            clean_stmt = "\n".join(lines).strip()
            if clean_stmt:
                statements.append(clean_stmt)

        select_outputs = []
        for stmt in statements:
            if stmt.upper().startswith("PRAGMA"):
                conn.execute(stmt)
                continue
            rows = conn.execute(stmt).fetchall()
            select_outputs.append((stmt.splitlines()[0], rows))

        # Verify key reporting outputs from seed data
        assert len(select_outputs) >= 8
        # Query 1: active/completed joined appointments -> 7 rows
        assert len(select_outputs[0][1]) == 7
        # Query 2: KPI summary -> (7, 3, 4, 2900.0, ...)
        kpi_row = select_outputs[1][1][0]
        assert kpi_row[0] == 7
        assert kpi_row[1] == 3
        assert kpi_row[3] == pytest.approx(2900.0)
        # Query 8: EXPLAIN QUERY PLAN uses indexes
        plan_1 = " ".join(str(x) for r in select_outputs[-2][1] for x in r)
        plan_2 = " ".join(str(x) for r in select_outputs[-1][1] for x in r)
        assert "idx_appointments_patient" in plan_1
        assert "idx_appointments_staff_date_time" in plan_2
    finally:
        conn.close()

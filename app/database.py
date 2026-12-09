from pathlib import Path

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker

from app.models.models import Base


DATABASE_PATH = Path(__file__).resolve().parents[1] / "riverside_medical_db.sqlite"

INDEX_STATEMENTS = (
    "CREATE INDEX IF NOT EXISTS idx_patients_name ON patients (last_name, first_name)",
    "CREATE INDEX IF NOT EXISTS idx_staffs_name ON staffs (last_name, first_name)",
    "CREATE INDEX IF NOT EXISTS idx_appointments_patient ON appointments (patient_id)",
    "CREATE INDEX IF NOT EXISTS idx_appointments_staff_date_time ON appointments (staff_id, appointment_date, appointment_time)",
    "CREATE INDEX IF NOT EXISTS idx_appointments_service ON appointments (service_id)",
    "CREATE INDEX IF NOT EXISTS idx_appointments_date_status ON appointments (appointment_date, status)",
)


def create_sqlite_engine(db_path=DATABASE_PATH):
    """Create a SQLite engine with foreign key enforcement enabled."""
    sqlite_engine = create_engine(
        f"sqlite:///{db_path}",
        echo=False,
        connect_args={"check_same_thread": False}
    )

    @event.listens_for(sqlite_engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return sqlite_engine


def _migrate_existing_schema(target_engine):
    """Apply backward-compatible schema additions and secondary indexes."""
    with target_engine.begin() as conn:
        cols = {
            row[1]
            for row in conn.execute(text("PRAGMA table_info(appointments)")).fetchall()
        }
        if "appointment_time" not in cols:
            conn.execute(
                text(
                    "ALTER TABLE appointments "
                    "ADD COLUMN appointment_time VARCHAR(5) NOT NULL DEFAULT '09:00'"
                )
            )
        if "administrative_notes" not in cols:
            conn.execute(
                text(
                    "ALTER TABLE appointments "
                    "ADD COLUMN administrative_notes TEXT"
                )
            )
        for stmt in INDEX_STATEMENTS:
            conn.execute(text(stmt))


engine = create_sqlite_engine(DATABASE_PATH)

# Session factory
SessionLocal = sessionmaker(
    bind=engine,
    expire_on_commit=False
)


def init_db(target_engine=engine):
    """Create database tables, apply lightweight migrations, and ensure indexes."""
    Base.metadata.create_all(target_engine)
    _migrate_existing_schema(target_engine)

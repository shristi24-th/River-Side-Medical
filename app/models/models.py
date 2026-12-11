
from datetime import date, datetime

from sqlalchemy import (
    String,
    Float,
    Date,
    DateTime,
    Boolean,
    ForeignKey,
    CheckConstraint,
    Index,
    UniqueConstraint,
    func
)

from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship
)


# Base class
class Base(DeclarativeBase):
    pass


# User Admin
class User(Base):
    __tablename__ = "user_admin"

    user_admin_id: Mapped[str] = mapped_column(
        String(255), primary_key=True
    )
    first_name: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    middle_name: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    last_name: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    username: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True
    )
    password_hash: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    email: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp()
    )


# Patients
class Patient(Base):
    __tablename__ = "patients"

    __table_args__ = (
        CheckConstraint(
            "gender IN ('MALE', 'FEMALE')",
            name="check_gender"
        ),
        Index("idx_patients_name", "last_name", "first_name"),
    )

    patient_id: Mapped[str] = mapped_column(
        String(255), primary_key=True
    )
    first_name: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    middle_name: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    last_name: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    date_of_birth: Mapped[date | None] = mapped_column(
        Date, nullable=True
    )
    gender: Mapped[str | None] = mapped_column(
        String(20), nullable=True
    )
    phone: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True
    )
    email: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True
    )
    address: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    registration_date: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp()
    )

    appointments = relationship(
        "Appointment",
        back_populates="patient",
        passive_deletes="all"
    )


# Staffs
class Staff(Base):
    __tablename__ = "staffs"

    __table_args__ = (
        CheckConstraint(
            "gender IN ('MALE', 'FEMALE')",
            name="check_gender"
        ),
        Index("idx_staffs_name", "last_name", "first_name"),
    )

    staff_id: Mapped[str] = mapped_column(
        String(255), primary_key=True
    )
    first_name: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    middle_name: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    last_name: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    email: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True
    )
    phone: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True
    )
    date_of_birth: Mapped[date | None] = mapped_column(
        Date, nullable=True
    )
    gender: Mapped[str | None] = mapped_column(
        String(20), nullable=True
    )
    employment_date: Mapped[date | None] = mapped_column(
        Date, nullable=True
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="1"
    )


# Roles
class Role(Base):
    __tablename__ = "roles"

    role_id: Mapped[str] = mapped_column(
        String(255), primary_key=True
    )
    role_name: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True
    )
    description: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )


# Staff Roles
class StaffRole(Base):
    __tablename__ = "staff_roles"

    staff_id: Mapped[str] = mapped_column(
        String(255),
        ForeignKey("staffs.staff_id"),
        primary_key=True,
        nullable=False
    )
    role_id: Mapped[str] = mapped_column(
        String(255),
        ForeignKey("roles.role_id"),
        primary_key=True,
        nullable=False
    )
    added_on: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp()
    )


# Services
class Service(Base):
    __tablename__ = "services"

    __table_args__ = (
        CheckConstraint(
            "fee >= 0",
            name="check_service_fee_non_negative"
        ),
    )

    service_id: Mapped[str] = mapped_column(
        String(255), primary_key=True
    )
    name: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True
    )
    description: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    fee: Mapped[float] = mapped_column(
        Float, nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="1"
    )
    added_on: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp()
    )


# Service Providers
class ServiceProvider(Base):
    __tablename__ = "service_providers"

    service_id: Mapped[str] = mapped_column(
        String(255),
        ForeignKey("services.service_id"),
        primary_key=True,
        nullable=False
    )
    staff_id: Mapped[str] = mapped_column(
        String(255),
        ForeignKey("staffs.staff_id"),
        primary_key=True,
        nullable=False
    )


# Appointments
class Appointment(Base):
    __tablename__ = "appointments"

    __table_args__ = (
        CheckConstraint(
            "status IN ('Scheduled', 'Confirmed', 'Completed', "
            "'Cancelled', 'No-show')",
            name="check_appointment_status"
        ),
        CheckConstraint(
            "appointment_time GLOB '[0-2][0-9]:[0-5][0-9]'",
            name="check_appointment_time_format"
        ),
        CheckConstraint(
            "previous_appointment_id IS NULL OR "
            "previous_appointment_id != appointment_id",
            name="check_no_self_follow_up"
        ),
        Index("idx_appointments_patient", "patient_id"),
        Index(
            "idx_appointments_staff_date_time",
            "staff_id",
            "appointment_date",
            "appointment_time"
        ),
        Index("idx_appointments_service", "service_id"),
        Index("idx_appointments_date_status", "appointment_date", "status"),
    )

    appointment_id: Mapped[str] = mapped_column(
        String(255), primary_key=True
    )
    patient_id: Mapped[str] = mapped_column(
        String(255),
        ForeignKey("patients.patient_id"),
        nullable=False
    )
    staff_id: Mapped[str] = mapped_column(
        String(255),
        ForeignKey("staffs.staff_id"),
        nullable=False
    )
    service_id: Mapped[str] = mapped_column(
        String(255),
        ForeignKey("services.service_id"),
        nullable=False
    )
    appointment_date: Mapped[date] = mapped_column(
        Date, nullable=False
    )
    appointment_time: Mapped[str] = mapped_column(
        String(5),
        nullable=False,
        default="09:00",
        server_default="09:00"
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="Scheduled",
        server_default="Scheduled"
    )
    reason_for_visit: Mapped[str] = mapped_column(
        String, nullable=False
    )
    outcome: Mapped[str | None] = mapped_column(
        String, nullable=True
    )
    administrative_notes: Mapped[str | None] = mapped_column(
        String, nullable=True
    )
    follow_up_required: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="0"
    )
    previous_appointment_id: Mapped[str | None] = mapped_column(
        String(255),
        ForeignKey("appointments.appointment_id"),
        nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp()
    )
    next_appointment_date: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )

    patient = relationship(
        "Patient",
        back_populates="appointments"
    )
    staff = relationship("Staff")
    service = relationship("Service")

    previous_appointment = relationship(
        "Appointment",
        remote_side=lambda: [Appointment.appointment_id],
        foreign_keys=[previous_appointment_id]
    )

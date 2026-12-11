# Riverside Medical Centre — Database-Driven Application

**Module:** CPS7003 Database Systems (Assessment 2: Software Artefact with Report)

A four-tier Python and SQLite desktop application for managing synthetic patient records, healthcare staff, clinical roles, services, appointments, and clinic reporting summaries.

## Project Architecture

1. **Database Layer (`app/database.py`, `app/models/models.py`, `riverside_medical.sql`)**: SQLite database (`riverside_medical_db.sqlite`) with foreign key enforcement (`PRAGMA foreign_keys=ON`), `CHECK`/`UNIQUE`/`NOT NULL` constraints, composite primary keys, self-referential follow-up chains, and six secondary indexes.
2. **Data Access Layer (`app/dao/`, `app/daoimpl/`)**: Generic `BaseDAOImpl` and `BridgeDAOImpl` funnelled through transactional `_run()` error handling, plus `ReportingDAOImpl` for multi-table `JOIN`, `GROUP BY`/`HAVING`, aggregate KPIs, and `EXPLAIN QUERY PLAN`.
3. **Business Logic Layer (`app/service/`, `app/serviceimpl/`)**: `HealthcareService` (domain validation, provider qualification checks, status transition rules, staff/patient scheduling conflict detection) and `AuthService` (PBKDF2-HMAC-SHA256 verification).
4. **Presentation Layer (`app/gui/`)**: Tkinter multi-tab GUI (`LoginWindow`, `HealthcareApp`, `CRUDFrame`, `AppointmentHistoryFrame`, `ReportsSummaryFrame`, `theme.py`).

## Setup & Execution

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

### Synthetic Demo Credentials
- **Username:** `admin` | **Password:** `admin123`
- Additional seeded synthetic accounts (`alex.morgan` .. `kevin.young`) use `Riverside#2026`.

## Running Tests & SQL Verification

```bash
pytest -v
```

Standalone SQL scripts:
- `riverside_medical.sql`: Full relational DDL, indexes, and synthetic seed data.
- `reporting_queries.sql`: Verified `JOIN`, `WHERE`, `ORDER BY`, `COUNT`/`SUM`/`AVG`/`MIN`/`MAX`, `GROUP BY`/`HAVING`, `NOT EXISTS` subquery, and `EXPLAIN QUERY PLAN` queries.

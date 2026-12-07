from app.database import init_db, SessionLocal
from app.daoimpl.sepecific_dao_impl import build_dao_registry
from app.serviceimpl.healthcare_service_impl import HealthcareService
from app.gui.main_window import HealthcareApp


def main():
    # Initialize database
    init_db()

    # Initialize DAO layer
    dao_registry = build_dao_registry(SessionLocal)

    # Initialize service layer
    service = HealthcareService(dao_registry)

    # Start login screen
    app = HealthcareApp(service)
    app.mainloop()


if __name__ == "__main__":
    main()

from app.database import init_db, SessionLocal
from app.daoimpl.sepecific_dao_impl import build_dao_registry
from app.serviceimpl.healthcare_service_impl import HealthcareService
from app.gui.login_window import LoginWindow
from app.models.models import User
from app.utils.password_utils import verify_password
from app.daoimpl.sepecific_dao_impl import build_dao_registry
from app.serviceimpl.auth_service_impl import AuthService

def main():
    # Initialize database
    init_db()

    # Initialize DAO layer
    dao_registry = build_dao_registry(SessionLocal)

    # Initialize service layer
    service = HealthcareService(dao_registry)

    # Start login screen
    app = LoginWindow(service)
    app.mainloop()


if __name__ == "__main__":
    main()

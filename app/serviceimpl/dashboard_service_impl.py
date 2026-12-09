from app.service.dashboard_service import DashboardService


class DashboardServiceImpl(DashboardService):

    def __init__(self, dashboard_dao):
        self.dashboard_dao = dashboard_dao

    def get_dashboard_data(self):
        return {
            "summary": self.dashboard_dao.get_summary(),
            "status": self.dashboard_dao.get_appointments_by_status(),
            "services": self.dashboard_dao.get_appointments_by_service(),
            "busy_services": self.dashboard_dao.get_busy_services(),
            "upcoming": self.dashboard_dao.get_upcoming_appointments()
        }

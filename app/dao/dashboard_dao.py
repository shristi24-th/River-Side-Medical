from abc import ABC, abstractmethod


class DashboardDAO(ABC):

    @abstractmethod
    def get_summary(self):
        pass

    @abstractmethod
    def get_appointments_by_status(self):
        pass

    @abstractmethod
    def get_appointments_by_service(self):
        pass

    @abstractmethod
    def get_busy_services(self):
        pass

    @abstractmethod
    def get_upcoming_appointments(self, limit=10):
        pass

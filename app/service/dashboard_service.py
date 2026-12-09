from abc import ABC, abstractmethod


class DashboardService(ABC):

    @abstractmethod
    def get_dashboard_data(self):
        pass

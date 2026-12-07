from abc import ABC, abstractmethod


class DAO(ABC):

    @abstractmethod
    def create(self, data: dict):
        pass

    @abstractmethod
    def get_all(self):
        pass

    @abstractmethod
    def get_by_id(self, record_id):
        pass

    @abstractmethod
    def update(self, record_id, data: dict):
        pass

    @abstractmethod
    def delete(self, record_id):
        pass

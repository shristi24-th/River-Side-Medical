from abc import ABC, abstractmethod


class BaseService(ABC):

    @abstractmethod
    def create(self, entity_name, data):
        pass

    @abstractmethod
    def get_all(self, entity_name):
        pass

    @abstractmethod
    def get_by_id(self, entity_name, record_id):
        pass

    @abstractmethod
    def update(self, entity_name, record_id, data):
        pass

    @abstractmethod
    def delete(self, entity_name, record_id):
        pass

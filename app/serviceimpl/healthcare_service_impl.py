from app.service.base_service import BaseService


class HealthcareService(BaseService):

    def __init__(self, dao_registry):

        self.daos = dao_registry

    # Get DAO
    def _dao(self, entity_name):

        if entity_name not in self.daos:

            raise ValueError(
                f"Unknown entity: {entity_name}"
            )

        return self.daos[entity_name]

    # CREATE
    def create(self, entity_name, data):

        return self._dao(entity_name).create(data)

    # READ ALL
    def get_all(self, entity_name):

        return self._dao(entity_name).get_all()

    # READ ONE
    def get_by_id(self, entity_name, record_id):

        return self._dao(entity_name).get_by_id(record_id)

    # UPDATE
    def update(self, entity_name, record_id, data):

        return self._dao(entity_name).update(
            record_id,
            data
        )

    # DELETE
    def delete(self, entity_name, record_id):

        return self._dao(entity_name).delete(record_id)


from app.utils.password_utils import verify_password


class AuthService:

    def __init__(self, user_dao):
        self.user_dao = user_dao

    def login(self, username, password):

        if not username or not password:
            raise ValueError(
                "Username and password are required."
            )

        user = self.user_dao.get_by_username(username.strip())

        if user is None:
            return None

        if not verify_password(password, user.password_hash):
            return None

        return user

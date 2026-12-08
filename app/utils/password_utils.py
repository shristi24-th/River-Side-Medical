
import hashlib
import secrets
import hmac

ITERATIONS = 600000


def hash_password(password):
    salt = secrets.token_hex(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        ITERATIONS
    ).hex()

    return f"pbkdf2${salt}${digest}"


def verify_password(password, stored_hash):
    try:
        algorithm, salt, original_hash = stored_hash.strip().split("$")

        if algorithm != "pbkdf2":
            return False

        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            ITERATIONS
        ).hex()

        return hmac.compare_digest(digest, original_hash)

    except (ValueError, TypeError, AttributeError):
        return False

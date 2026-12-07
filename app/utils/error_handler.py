
import re

from sqlalchemy.exc import IntegrityError


def layman_integrity_message(error: IntegrityError, operation: str) -> str:

    msg = str(error.orig) if getattr(error, "orig", None) else str(error)

    # Duplicate value
    unique = re.search(
        r"UNIQUE constraint failed: \w+\.(\w+)",
        msg
    )

    if unique:

        column = unique.group(1).replace("_", " ").title()

        return f"{column} already exists. Please use a different value."

    # Foreign key error
    if "FOREIGN KEY constraint failed" in msg:

        if operation == "delete":

            return (
                "This record cannot be deleted because "
                "other records refer to it."
            )

        return (
            "One of the referenced records does not exist. "
            "Please check the entered IDs."
        )

    # Required field error
    not_null = re.search(
        r"NOT NULL constraint failed: \w+\.(\w+)",
        msg
    )

    if not_null:

        column = not_null.group(1).replace("_", " ").title()

        return f"{column} is required."

    # Check constraint error
    if "CHECK constraint failed" in msg:

        return "A value is not allowed. Please check the entered values."

    return f"Database constraint error: {msg}"

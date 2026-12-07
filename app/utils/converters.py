
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Boolean, Float, Integer


def convert_value(column, raw_value):

    if raw_value == "":

        if column.nullable:
            return None

        if column.server_default is not None or column.default is not None:
            return None

        raise ValueError(
            f"{column.name.replace('_', ' ').title()} is required."
        )

    col_type = column.type

    # Boolean
    if isinstance(col_type, Boolean):

        value = raw_value.lower()

        if value in ("true", "1", "yes"):
            return True

        if value in ("false", "0", "no"):
            return False

        raise ValueError(
            f"{column.name} must be True or False."
        )

    # DateTime
    if isinstance(col_type, DateTime):

        try:
            return datetime.fromisoformat(raw_value)

        except ValueError:
            raise ValueError(
                f"{column.name} must use YYYY-MM-DD HH:MM:SS."
            )

    # Date
    if isinstance(col_type, Date):

        try:
            return date.fromisoformat(raw_value)

        except ValueError:
            raise ValueError(
                f"{column.name} must use YYYY-MM-DD."
            )

    # Float
    if isinstance(col_type, Float):
        return float(raw_value)

    # Integer
    if isinstance(col_type, Integer):
        return int(raw_value)

    return raw_value

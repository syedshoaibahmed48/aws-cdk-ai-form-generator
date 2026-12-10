import uuid
import re


EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def is_valid_email(value):
    return isinstance(value, str) and len(value) <= 254 and bool(EMAIL_REGEX.match(value))


def is_valid_form_id(value):
    try:
        return str(uuid.UUID(value)) == value
    except ValueError:
        return False
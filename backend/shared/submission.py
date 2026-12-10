import re
from datetime import datetime
from decimal import Decimal

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
URL = re.compile(r"^https?://\S+$")

def _empty(value):
    return value is None or value == "" or value == []


def _check(field, value):
    kind = field["type"]
    if kind in ("text", "textarea", "email", "tel", "url"):
        if not isinstance(value, str):
            return "must be text"
        if len(value) > int(field.get("maxlength", 2000)):
            return "is too long"
        if kind == "email" and not EMAIL.match(value):
            return "must be a valid email"
        if kind == "url" and not URL.match(value):
            return "must be a valid URL"
    elif kind == "number":
        if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
            return "must be a number"
        if "min" in field and value < field["min"]:
            return f"must be at least {field['min']}"
        if "max" in field and value > field["max"]:
            return f"must be at most {field['max']}"
    elif kind == "date":
        try:
            datetime.strptime(value, "%Y-%m-%d")
        except (TypeError, ValueError):
            return "must be a date (YYYY-MM-DD)"
    elif kind == "time":
        try:
            datetime.strptime(value, "%H:%M")
        except (TypeError, ValueError):
            return "must be a time (HH:MM)"
    elif kind in ("select", "radio"):
        if value not in field["options"]:
            return "must be one of the options"
    elif kind == "checkbox":
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            return "must be a list of options"
        if len(set(value)) != len(value) or not set(value) <= set(field["options"]):
            return "contains an invalid option"
    return None


def validate_submission(definition, submission):
    """Return a list of error messages. An empty list means the submission are valid."""
    if not isinstance(submission, dict):
        return ["submission must be an object"]

    fields = {f["id"]: f for f in definition["fields"]}
    errors = [f"Unknown field {key}" for key in submission if key not in fields]

    for field_id, field in fields.items():
        value = submission.get(field_id)
        if _empty(value):
            if field.get("required"):
                errors.append(f"{field['label']} is required")
            continue
        problem = _check(field, value)
        if problem:
            errors.append(f"{field['label']}: {problem}")
    return errors
import re
from decimal import Decimal

FIELD_TYPES = ["text", "textarea", "email", "number", "date", "time", "tel", "url", "select", "radio", "checkbox"]
OPTION_TYPES = {"select", "radio", "checkbox"}
TEXT_TYPES = {"text", "textarea"}
TOP_KEYS = {"title", "description", "fields"}
FIELD_KEYS = {"id", "label", "type", "required", "min", "max", "maxlength", "options"}
ID_PATTERN = re.compile(r"^q\d+$")

# Conservative JSON Schema for the model's tool call (the AI Lambda uses this). validate() enforces the rest.
TOOL_NAME = "create_form"
TOOL_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "description": "Form title, 1-100 characters"},
        "description": {"type": "string", "description": "Optional short intro, up to 300 characters"},
        "fields": {
            "type": "array",
            "description": "1-30 form fields, in the order they should appear",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string", "description": "q1, q2, q3, ... unique"},
                    "label": {"type": "string", "description": "The question text"},
                    "type": {"type": "string", "enum": FIELD_TYPES},
                    "required": {"type": "boolean", "description": "Defaults to false. Omit when false"},
                    "min": {"type": "number", "description": "number fields only"},
                    "max": {"type": "number", "description": "number fields only"},
                    "maxlength": {"type": "integer", "description": "text and textarea only"},
                    "options": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "2-20 choices. Only for select, radio and checkbox",
                    },
                },
                "required": ["id", "label", "type"],
            },
        },
    },
    "required": ["title", "fields"],
}


def _is_number(value):
    return isinstance(value, (int, float, Decimal)) and not isinstance(value, bool)

# validates field id, attributes, type and options
def _check_field(field, position, seen_ids): 
    if not isinstance(field, dict):
        return [f"Field {position}: must be an object"]

    name = field.get("id") if isinstance(field.get("id"), str) else f"#{position}"
    errors = []

    for key in field:
        if key not in FIELD_KEYS:
            errors.append(f'Field {name}: unknown property "{key}"')

    fid = field.get("id")
    if not isinstance(fid, str) or not ID_PATTERN.match(fid):
        errors.append(f'Field {name}: id must look like "q1", "q2", ...')
    elif fid in seen_ids:
        errors.append(f"Field {name}: duplicate id")
    else:
        seen_ids.add(fid)

    label = field.get("label")
    if not isinstance(label, str) or not 1 <= len(label) <= 200:
        errors.append(f"Field {name}: label must be a string of 1-200 characters")

    ftype = field.get("type")
    if ftype not in FIELD_TYPES:
        errors.append(f'Field {name}: type "{ftype}" is not supported')
        return errors  # the checks below depend on a valid type

    if "required" in field and not isinstance(field["required"], bool):
        errors.append(f"Field {name}: required must be true or false")

    has_options = "options" in field
    if ftype in OPTION_TYPES:
        options = field.get("options")
        if not has_options:
            errors.append(f"Field {name}: {ftype} needs options")
        elif not isinstance(options, list) or not 2 <= len(options) <= 20:
            errors.append(f"Field {name}: options must be 2-20 items")
        elif not all(isinstance(o, str) and 1 <= len(o) <= 100 for o in options):
            errors.append(f"Field {name}: each option must be a string of 1-100 characters")
        elif len(set(options)) != len(options):
            errors.append(f"Field {name}: options must be unique")
    elif has_options:
        errors.append(f"Field {name}: options are not allowed on {ftype}")

    for key in ("min", "max"):
        if key in field:
            if ftype != "number":
                errors.append(f"Field {name}: {key} is only allowed on number fields")
            elif not _is_number(field[key]):
                errors.append(f"Field {name}: {key} must be a number")
    if ftype == "number" and _is_number(field.get("min")) and _is_number(field.get("max")) and field["min"] > field["max"]:
        errors.append(f"Field {name}: min is greater than max")

    if "maxlength" in field:
        value = field["maxlength"]
        if ftype not in TEXT_TYPES:
            errors.append(f"Field {name}: maxlength is only allowed on text and textarea")
        elif not isinstance(value, int) or isinstance(value, bool) or not 1 <= value <= 2000:
            errors.append(f"Field {name}: maxlength must be an integer from 1 to 2000")

    return errors


def validate(form):
    """Return a list of error strings. An empty list means the form definition is valid."""
    if not isinstance(form, dict):
        return ["Form definition must be a JSON object"]

    errors = [f'Unknown top-level property "{key}"' for key in form if key not in TOP_KEYS]

    title = form.get("title")
    if not isinstance(title, str) or not 1 <= len(title) <= 100:
        errors.append("title must be a string of 1-100 characters")

    description = form.get("description")
    if description is not None and (not isinstance(description, str) or len(description) > 300):
        errors.append("description must be a string of up to 300 characters")

    fields = form.get("fields")
    if not isinstance(fields, list) or not 1 <= len(fields) <= 30:
        errors.append("fields must be an array of 1-30 items")
        return errors

    seen_ids = set()
    for position, field in enumerate(fields, start=1):
        errors.extend(_check_field(field, position, seen_ids))
    return errors
import json
from decimal import Decimal


def _default(value):
    # DynamoDB returns numbers as Decimal, which json cannot write
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    raise TypeError(f"Cannot serialize {type(value)}")


def respond(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body, default=_default),
    }

def parse_json(body):
    """Parse JSON with numbers as Decimal (DynamoDB needs that) and reject NaN and Infinity."""
    def reject(name):
        raise ValueError(name)
    return json.loads(body, parse_float=Decimal, parse_constant=reject)
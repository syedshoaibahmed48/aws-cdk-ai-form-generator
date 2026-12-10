import json
import os
from datetime import datetime, timezone
from decimal import Decimal

import boto3

from shared.http import respond
from shared.items import response_item
from shared.submission import validate_submission
from shared.validators import is_valid_form_id

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
MAX_BODY_BYTES = 32 * 1024


def _reject_constant(name):
    raise ValueError(name)  # blocks NaN and Infinity


def get_form(form_id):
    return table.get_item(Key={"pk": f"FORM#{form_id}", "sk": "META"}).get("Item")


def handler(event, context):
    route = event["routeKey"]
    form_id = event["pathParameters"]["id"]

    if not is_valid_form_id(form_id):
        return respond(404, {"errors": ["Form not found"]})

    form = get_form(form_id)
    if not form:
        return respond(404, {"errors": ["Form not found"]})

    if route == "GET /api/forms/{id}":
        return respond(200, {
            "id": form_id,
            "owner": form["owner"],
            "createdAt": form["createdAt"],
            "definition": form["definition"],
        })

    if route == "POST /api/forms/{id}/responses":
        body = event.get("body") or ""
        if len(body.encode()) > MAX_BODY_BYTES:
            return respond(413, {"errors": ["Request too large"]})
        try:
            payload = json.loads(body, parse_float=Decimal, parse_constant=_reject_constant)
        except ValueError:
            return respond(400, {"errors": ["Body must be valid JSON"]})

        submission = payload.get("submission") if isinstance(payload, dict) else None
        errors = validate_submission(form["definition"], submission)
        if errors:
            return respond(400, {"errors": errors})

        submitted_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        table.put_item(Item=response_item(form_id, submission, submitted_at))
        return respond(201, {"ok": True})

    return respond(404, {"errors": ["Not found"]})
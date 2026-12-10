import json
import os
from datetime import datetime, timezone
import uuid

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from shared.http import respond, parse_json
from shared.items import user_item, form_item
from shared.validators import is_valid_email, is_valid_form_id
from shared.form_spec import validate as validate_definition

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
MAX_BODY_BYTES = 4 * 1024
MAX_FORMS = 100
MAX_SUBMISSIONS = 1000
MAX_FORM_BODY_BYTES = 64 * 1024


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def current_user(event):
    email = (event.get("headers") or {}).get("x-user-email", "").strip().lower()
    if not is_valid_email(email):
        return None
    found = table.get_item(Key={"pk": f"USER#{email}", "sk": "PROFILE"})
    return email if "Item" in found else None


def form_exists(form_id):
    return "Item" in table.get_item(Key={"pk": f"FORM#{form_id}", "sk": "META"})


def sign_in(event):
    """Create the user if new. Succeeds either way, so nobody gets locked out."""
    body = event.get("body") or ""
    if len(body.encode()) > MAX_BODY_BYTES:
        return respond(413, {"errors": ["Request too large"]})
    try:
        payload = json.loads(body)
    except ValueError:
        return respond(400, {"errors": ["Body must be valid JSON"]})

    email = payload.get("email") if isinstance(payload, dict) else None
    email = email.strip().lower() if isinstance(email, str) else ""
    if not is_valid_email(email):
        return respond(400, {"errors": ["Enter a valid email"]})

    try:
        table.put_item(Item=user_item(email, now_iso()), ConditionExpression="attribute_not_exists(pk)")
    except ClientError as error:
        if error.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise
    return respond(200, {"email": email})


def count_submissions(form_id):
    query = {
        "KeyConditionExpression": Key("pk").eq(f"FORM#{form_id}") & Key("sk").begins_with("RESP#"),
        "Select": "COUNT",
    }
    total = 0
    while True:
        page = table.query(**query)
        total += page["Count"]
        if "LastEvaluatedKey" not in page:
            return total
        query["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def list_forms():
    page = table.query(
        IndexName="forms-by-created-at",
        KeyConditionExpression=Key("gsi1pk").eq("FORM"),
        ScanIndexForward=False,  # newest first
        Limit=MAX_FORMS,
        ProjectionExpression="pk, #t, #o, createdAt",
        ExpressionAttributeNames={"#t": "title", "#o": "owner"},  # owner is a reserved word
    )
    forms = []
    for item in page["Items"]:
        form_id = item["pk"].removeprefix("FORM#")
        forms.append({
            "id": form_id,
            "title": item["title"],
            "owner": item["owner"],
            "createdAt": item["createdAt"],
            "responseCount": count_submissions(form_id),
        })
    return respond(200, {"forms": forms})


def list_submissions(form_id):
    page = table.query(
        KeyConditionExpression=Key("pk").eq(f"FORM#{form_id}") & Key("sk").begins_with("RESP#"),
        ScanIndexForward=False,  # newest first
        Limit=MAX_SUBMISSIONS,
    )
    submissions = [
        {"id": item["sk"], "submittedAt": item["submittedAt"], "submission": item["submission"]}
        for item in page["Items"]
    ]
    return respond(200, {"submissions": submissions})

def save_form(event, owner):
    body = event.get("body") or ""
    if len(body.encode()) > MAX_FORM_BODY_BYTES:
        return respond(413, {"errors": ["Request too large"]})
    try:
        payload = parse_json(body)
    except ValueError:
        return respond(400, {"errors": ["Body must be valid JSON"]})

    definition = payload.get("definition") if isinstance(payload, dict) else None
    errors = validate_definition(definition)
    if errors:
        return respond(400, {"errors": errors})

    form_id = str(uuid.uuid4())
    table.put_item(Item=form_item(form_id, definition, owner, now_iso()))
    return respond(201, {"id": form_id})

def delete_form(form_id):
    """Delete the form and every submission, which all share the same pk."""
    query = {"KeyConditionExpression": Key("pk").eq(f"FORM#{form_id}"), "ProjectionExpression": "pk, sk"}
    with table.batch_writer() as batch:
        while True: # Query page by page, using LastEvaluatedKey as ExclusiveStartKey to fetch the next page, until no more pages remain.
            page = table.query(**query)
            for item in page["Items"]:
                batch.delete_item(Key={"pk": item["pk"], "sk": item["sk"]})
            if "ExclusiveStartKey" not in page: # check if more records, coz query returns paginated records
                break
            query["ExclusiveStartKey"] = page["LastEvaluatedKey"]
    return respond(200, {"ok": True})


def handler(event, context):
    route = event["routeKey"]

    if route == "POST /api/users":
        return sign_in(event)

    user = current_user(event)

    if user is None:
        return respond(401, {"errors": ["Sign in required"]})

    if route == "POST /api/forms":
        return save_form(event, user)
    if route == "GET /api/forms":
        return list_forms()

    form_id = (event.get("pathParameters") or {}).get("id")
    if not is_valid_form_id(form_id) or not form_exists(form_id):
        return respond(404, {"errors": ["Form not found"]})

    if route == "GET /api/forms/{id}/responses":
        return list_submissions(form_id)
    if route == "DELETE /api/forms/{id}":
        return delete_form(form_id)

    return respond(404, {"errors": ["Not found"]})
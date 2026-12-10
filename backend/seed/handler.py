import json
import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
import uuid
import boto3

from shared.items import form_item, response_item, user_item

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
SEED_FILE = Path(__file__).parent / "seed_data.json"


def iso(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def handler(event, context):
    # Seed if table empty
    if table.scan(Limit=1)["Items"]:
        return {"skipped": "table already has data"}

    # because DynamoDB rejects float values, so read numbers with decimals as Decimal
    data = json.loads(SEED_FILE.read_text(), parse_float=Decimal)
    now = datetime.now(timezone.utc)
    owner = data["owner"]

    with table.batch_writer() as batch:
        batch.put_item(Item=user_item(owner, iso(now - timedelta(days=7))))
        for form in data["forms"]:
            form_id = str(uuid.uuid4())
            created = iso(now - timedelta(days=form["createdDaysAgo"]))
            batch.put_item(Item=form_item(form_id, form["definition"], owner, created))
            for resp in form["responses"]:
                submitted = iso(now - timedelta(hours=resp["hoursAgo"]))
                batch.put_item(Item=response_item(form_id, resp["submission"], submitted))

    return {"seededForms": len(data["forms"])}
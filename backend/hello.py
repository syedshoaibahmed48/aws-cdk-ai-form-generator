import json


def handler(event, context):
    # Response shape expected by API Gateway HTTP APIs
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"message": "hello"}),
    }
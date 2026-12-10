import json
import os

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from shared.auth import current_user
from shared.form_spec import TOOL_NAME, TOOL_SCHEMA, validate
from shared.http import parse_json, respond
from shared.prompts import SYSTEM_PROMPT

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
# Short timeouts and no automatic retries, so two model calls always fit inside the Lambda timeout
bedrock = boto3.client(
    "bedrock-runtime",
    config=Config(connect_timeout=5, read_timeout=12, retries={"max_attempts": 0}),
)

MODEL_ID = os.environ["MODEL_ID"]
MAX_BODY_BYTES = 8 * 1024
MAX_PROMPT_CHARS = 1000
MAX_OUTPUT_TOKENS = 2000

TOOL_SPEC = {"toolSpec": {"name": TOOL_NAME, "description": "Create the form.", "inputSchema": {"json": TOOL_SCHEMA}}}
TOOL_CONFIG_FORCED = {"tools": [TOOL_SPEC], "toolChoice": {"tool": {"name": TOOL_NAME}}}
TOOL_CONFIG_AUTO = {"tools": [TOOL_SPEC]}


def call_model(user_text):
    """One model call. Returns (form, errors). An empty errors list means the form is valid."""
    kwargs = dict(
        modelId=MODEL_ID,
        system=[{"text": SYSTEM_PROMPT}],
        messages=[{"role": "user", "content": [{"text": user_text}]}],
        inferenceConfig={"maxTokens": MAX_OUTPUT_TOKENS, "temperature": 0},
        toolConfig=TOOL_CONFIG_FORCED,
    )
    try:
        response = bedrock.converse(**kwargs)
    except ClientError as error:
        if "toolChoice" not in str(error):
            raise
        kwargs["toolConfig"] = TOOL_CONFIG_AUTO  # some models do not accept a forced tool choice
        response = bedrock.converse(**kwargs)

    for block in response["output"]["message"]["content"]:
        if "toolUse" in block:
            data = block["toolUse"]["input"]
            if isinstance(data, str):
                try:
                    data = json.loads(data)
                except ValueError:
                    return None, ["The model returned invalid JSON"]
            return data, validate(data)
    return None, ["The model did not return a form"]


def generate(prompt):
    form, errors = call_model(prompt)
    if errors:  # one retry, telling the model what was wrong
        feedback = "\n".join(f"- {e}" for e in errors)
        retry = f"{prompt}\n\nYour previous attempt was invalid:\n{feedback}\nFix these problems and call {TOOL_NAME} again."
        form, errors = call_model(retry)
    return form, errors


def handler(event, context):
    if current_user(event, table) is None:
        return respond(401, {"errors": ["Sign in required"]})

    body = event.get("body") or ""
    if len(body.encode()) > MAX_BODY_BYTES:
        return respond(413, {"errors": ["Request too large"]})
    try:
        payload = parse_json(body)
    except ValueError:
        return respond(400, {"errors": ["Body must be valid JSON"]})

    prompt = payload.get("prompt") if isinstance(payload, dict) else None
    prompt = prompt.strip() if isinstance(prompt, str) else ""
    if not 1 <= len(prompt) <= MAX_PROMPT_CHARS:
        return respond(400, {"errors": [f"Describe the form in 1 to {MAX_PROMPT_CHARS} characters"]})

    try:
        form, errors = generate(prompt)
    except (ClientError, BotoCoreError) as error:
        print(f"Bedrock call failed: {error}")  # goes to the function's log group
        return respond(502, {"errors": ["AI is unavailable right now. Try again in a moment."]})

    if errors:
        print(f"Invalid form after retry: {errors}")
        return respond(502, {"errors": ["Could not generate a valid form. Try rephrasing."]})

    return respond(200, {"definition": form})
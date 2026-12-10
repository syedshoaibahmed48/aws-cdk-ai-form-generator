import secrets


def user_item(email, created_at):
    return {"pk": f"USER#{email}", "sk": "PROFILE", "createdAt": created_at}


def form_item(form_id, definition, owner, created_at):
    return {
        "pk": f"FORM#{form_id}",
        "sk": "META",
        "title": definition["title"],
        "definition": definition,
        "owner": owner,
        "createdAt": created_at,
        # These two put the form in the forms-by-created-at index
        "gsi1pk": "FORM",
        "gsi1sk": created_at,
    }


def response_item(form_id, submission, submitted_at):
    return {
        "pk": f"FORM#{form_id}",
        "sk": f"RESP#{submitted_at}#{secrets.token_hex(3)}",
        "submission": submission,
        "submittedAt": submitted_at,
    }
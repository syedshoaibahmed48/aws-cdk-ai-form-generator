from shared.validators import is_valid_email


def current_user(event, table):
    """Demo-grade identity: trust the email header if that user has signed in before."""
    email = (event.get("headers") or {}).get("x-user-email", "").strip().lower()
    if not is_valid_email(email):
        return None
    found = table.get_item(Key={"pk": f"USER#{email}", "sk": "PROFILE"})
    return email if "Item" in found else None
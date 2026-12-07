"""HMAC signing for the Coupang Partners open API.

Python port of the HmacGenerator.java example in the official Partners API docs.
"""

import hashlib
import hmac
from datetime import datetime, timezone

ALGORITHM = "HmacSHA256"


def build_authorization(
    method: str,
    uri: str,
    access_key: str,
    secret_key: str,
    now: datetime | None = None,
) -> str:
    """Return the Authorization header value for one request.

    `uri` is the path with an optional query string. The signed message is
    signed-date + method + path + query, without the '?' separator.
    """
    parts = uri.split("?")
    if len(parts) > 2:
        raise ValueError("incorrect uri format")
    path = parts[0]
    query = parts[1] if len(parts) == 2 else ""

    signed_date = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).strftime("%y%m%dT%H%M%SZ")
    message = signed_date + method.upper() + path + query
    signature = hmac.new(secret_key.encode("utf-8"), message.encode("utf-8"), hashlib.sha256).hexdigest()

    return f"CEA algorithm={ALGORITHM}, access-key={access_key}, signed-date={signed_date}, signature={signature}"

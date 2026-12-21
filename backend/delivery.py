"""Deliver an exported PNG only to the authenticated Mini App user."""
import hmac
import json
import os
import secrets
import time
import urllib.request
from http.client import HTTPException
from urllib.parse import parse_qsl

MAX_PNG = 4_400_000


def recipient(raw, token):
    if not raw or len(raw) > 8192:
        raise ValueError
    pairs = parse_qsl(raw, keep_blank_values=True, strict_parsing=True, max_num_fields=32)
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError
    supplied = fields.pop("hash", "")
    check = "\n".join(f"{key}={value}" for key, value in sorted(fields.items()))
    secret = hmac.digest(b"WebAppData", token.encode(), "sha256")
    expected = hmac.digest(secret, check.encode(), "sha256").hex()
    if not hmac.compare_digest(expected.encode(), supplied.encode()):
        raise ValueError
    if not -30 <= time.time() - int(fields["auth_date"]) <= 3600:
        raise ValueError
    user_id = json.loads(fields["user"])["id"]
    if type(user_id) is not int or user_id <= 0:
        raise ValueError
    return user_id


def send_document(token, user_id, png):
    boundary = secrets.token_hex(24)
    body = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="chat_id"\r\n\r\n{user_id}\r\n'
        f'--{boundary}\r\nContent-Disposition: form-data; name="document"; filename="Teleframe.png"\r\n'
        'Content-Type: image/png\r\n\r\n'
    ).encode() + png + f"\r\n--{boundary}--\r\n".encode()
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendDocument", body,
        {"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(request, timeout=15) as result:
        return json.loads(result.read(65536)).get("ok") is True


def deliver(env, reply):
    if env.get("REQUEST_METHOD") == "OPTIONS":
        return reply(200, {})
    if env.get("REQUEST_METHOD") != "POST":
        return reply(405, {"error": "invalid"})
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        return reply(503, {"error": "unavailable"})
    try:
        user_id = recipient(env.get("HTTP_X_TELEGRAM_INIT_DATA"), token)
    except (ValueError, KeyError, TypeError):
        return reply(403, {"error": "auth"})
    length = env.get("CONTENT_LENGTH", "")
    if not length.isdecimal() or len(length) > 8 or not 0 < int(length) <= MAX_PNG:
        return reply(413, {"error": "large"})
    png = env["wsgi.input"].read(int(length))
    if (env.get("CONTENT_TYPE") != "image/png" or len(png) != int(length)
            or not png.startswith(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR")
            or not png.endswith(b"\0\0\0\0IEND\xaeB`\x82")):
        return reply(400, {"error": "invalid"})
    try:
        if send_document(token, user_id, png):
            return reply(200, {"ok": True})
    except (OSError, HTTPException, ValueError, AttributeError):
        pass
    return reply(502, {"error": "delivery"})

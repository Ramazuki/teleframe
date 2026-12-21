"""Small WSGI endpoint for the GitHub Pages editor. No server process on import."""
import json
from http import HTTPStatus
from urllib.parse import parse_qs

from backend.bot import webhook
from backend.delivery import deliver
from backend.drafts import open_draft
from backend.telegram import load, post_key

SITE = "https://ramazuki.github.io"
MAX_RESPONSE = 4_400_000


def application(environ, start_response):
    def reply(status, data):
        body = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
        if len(body) > MAX_RESPONSE:
            return reply(413, {"error": "large"})
        start_response(f"{status} {HTTPStatus(status).phrase}", [
            ("Content-Type", "application/json; charset=utf-8"),
            ("Content-Length", str(len(body))),
            ("Access-Control-Allow-Origin", SITE),
            ("Access-Control-Allow-Methods", "GET, POST, OPTIONS"),
            ("Access-Control-Allow-Headers", "Content-Type, X-Telegram-Init-Data"),
            ("Vary", "Origin"),
            ("Cache-Control", "no-store"),
            ("X-Content-Type-Options", "nosniff"),
        ])
        return [body]

    if environ.get("PATH_INFO") in {"/api/send", "/api/draft"}:
        if environ.get("HTTP_ORIGIN") != SITE:
            return reply(403, {"error": "forbidden"})
        if environ["PATH_INFO"] == "/api/draft":
            return open_draft(environ, reply)
        return deliver(environ, reply)
    if environ.get("PATH_INFO") == "/api/telegram":
        return webhook(environ, reply)
    if environ.get("PATH_INFO") != "/api/post":
        return reply(404, {"error": "missing"})
    if environ.get("REQUEST_METHOD") != "GET":
        return reply(405, {"error": "invalid"})
    if environ.get("HTTP_ORIGIN") != SITE:
        return reply(403, {"error": "forbidden"})
    try:
        args = parse_qs(environ.get("QUERY_STRING", ""), max_num_fields=1)
        key = post_key(args.get("url", [""])[0])
        return reply(200, load("https://t.me/" + key))
    except ValueError as exc:
        known = {"missing", "unsupported", "media", "large", "invalid"}
        return reply(400, {"error": str(exc) if str(exc) in known else "invalid"})
    except OSError:
        return reply(502, {"error": "network"})

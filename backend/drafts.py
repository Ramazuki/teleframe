"""Owner-bound, encrypted Telegram drafts. Never store file bytes or raw updates."""
import base64
import hmac
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from urllib.parse import urlencode
from urllib.request import Request, build_opener

from cryptography.fernet import Fernet, InvalidToken

from .custom_emoji import schedule
from .delivery import recipient
from .private_message import extract
from .storage import redis_credentials
from .telegram import NoRedirect, download

TTL = 3600
# Atomic first-item detection and fixed expiry, even for simultaneous album updates.
INSERT = """
local first = redis.call('EXISTS', KEYS[1]) == 0
redis.call('HSETNX', KEYS[1], ARGV[1], ARGV[2])
if first then
  redis.call('EXPIRE', KEYS[1], ARGV[3])
  return 1
end
return 0
"""


def command(*args):
    url, token = redis_credentials()
    if not url.startswith("https://") or not token:
        raise OSError("storage")
    req = Request(url, json.dumps(args).encode(),
                  {"Authorization":"Bearer "+token, "Content-Type":"application/json"})
    with build_opener(NoRedirect).open(req, timeout=4) as response:
        data = json.load(response)
    if "result" not in data:
        raise OSError("storage")
    return data["result"]


def secret():
    key = os.getenv("DRAFT_KEY")
    if not key:
        raise OSError("storage")
    return key.encode()


def digest(value):
    return hmac.digest(secret(), value.encode(), "sha256").hex()


def store(message):
    item = extract(message)
    if not item["spans"] and not item["attachment"]:
        raise ValueError("unsupported")
    owner = message["chat"]["id"]
    source = "album:"+message["media_group_id"] if message.get("media_group_id") else "msg:"+str(item["number"])
    draft = digest(f"draft:{owner}:{source}")
    key = digest(f"owner:{owner}:{draft}")
    payload = json.dumps([key, item], ensure_ascii=False).encode()
    encrypted = Fernet(secret()).encrypt(payload).decode()
    first = command("EVAL", INSERT, 1, key, digest(f"{key}:{item['number']}"), encrypted, TTL)
    return draft if first else None


def picture(token, file_id):
    api = "https://api.telegram.org/"
    opener = build_opener(NoRedirect)
    request = Request(api+"bot"+token+"/getFile", urlencode({"file_id":file_id}).encode())
    with opener.open(request, timeout=5) as response:
        path = json.load(response)["result"]["file_path"]
    if not re.fullmatch(r"[a-zA-Z0-9_/-]+\.(?:jpg|jpeg|png|webp)", path, re.I):
        raise ValueError("media")
    with opener.open(api+"file/bot"+token+"/"+path, timeout=7) as response:
        raw = response.read(3_100_001)
    if len(raw) > 3_100_000:
        raise ValueError("large")
    mime = path.rsplit(".", 1)[1].lower().replace("jpg","jpeg")
    return f"data:image/{mime};base64," + base64.b64encode(raw).decode()


def restore(owner, draft, token):
    key = digest(f"owner:{owner}:{draft}")
    cipher = Fernet(secret())
    items = []
    for record in command("HVALS", key):
        binding, item = json.loads(cipher.decrypt(record.encode(), ttl=TTL))
        if binding != key:
            raise InvalidToken
        items.append(item)
    if not items:
        raise InvalidToken
    items.sort(key=lambda i:i["number"])
    post = {k:items[0][k] for k in ("name","username","timestamp")}
    runs, attachments = [], []
    for item in items:
        if runs and item["spans"]:
            runs.append(["\n", False, False])
        runs.extend(item["spans"])
        if item["attachment"]:
            attachments.append(item["attachment"])
    with ThreadPoolExecutor(max_workers=5) as pool:
        icons = schedule([r[3] for r in runs if len(r)>3 and r[3]], pool, download)
        jobs = [(a, pool.submit(picture,token,file_id)) for a in attachments if (file_id := a.pop("file_id",None))]
        for a, job in jobs:
            try:
                a["src"] = job.result()
            except (OSError, HTTPException, KeyError, ValueError) as exc:
                if a["type"] == "photo":
                    raise ValueError("large" if str(exc) == "large" else "media") from None
        post["icons"] = {k:v for k,f in icons.items() if (v := f.result())}
    return dict(post, private=True, key="private", count="", views="", reactions=[],
                spans=runs, attachments=attachments, avatar=None, image=None)


def open_draft(env, reply):
    if env.get("REQUEST_METHOD") == "OPTIONS":
        return reply(200,{})
    if env.get("REQUEST_METHOD") != "POST" or env.get("CONTENT_LENGTH") != "64":
        return reply(400,{"error":"invalid"})
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        return reply(503,{"error":"unavailable"})
    try:
        owner = recipient(env.get("HTTP_X_TELEGRAM_INIT_DATA"), token)
    except (ValueError, KeyError, TypeError):
        return reply(403,{"error":"auth"})
    draft = env["wsgi.input"].read(64)
    if not re.fullmatch(b"[a-f0-9]{64}",draft):
        return reply(400,{"error":"invalid"})
    try:
        return reply(200,restore(owner,draft.decode(),token))
    except InvalidToken:
        return reply(404,{"error":"expired"})
    except ValueError as exc:
        return reply(400,{"error":"large" if str(exc)=="large" else "media"})
    except (OSError, HTTPException):
        return reply(503,{"error":"unavailable"})

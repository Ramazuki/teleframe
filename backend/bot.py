"""Private-chat bot replies returned directly in the Telegram webhook response."""
import hmac
import json
import os

from .bot_text import TEXT
from .telegram import post_key
from .albums import claim
from .drafts import store
from http.client import HTTPException

EDITOR = "https://ramazuki.github.io/tg-screener/"


def editor_reply(message):
    chat = message.get("chat", {})
    if chat.get("type") != "private":
        return {}
    group = message.get("media_group_id")
    result = {"method": "sendMessage", "chat_id": chat["id"]}
    text = message.get("text", "").strip()
    origin = message.get("forward_origin")
    code = (message.get("from", {}).get("language_code") or "").lower().split("-")[0]
    lang = "ru" if code == "ru" else "en"
    parts = text.split(maxsplit=1)
    command = parts[0].split("@")[0].lower() if parts and not origin else ""
    if command == "/help" and len(parts) == 2 and parts[1].lower() in TEXT:
        lang = parts[1].lower()
    labels = TEXT[lang]
    if message.get("has_protected_content"):
        return dict(result, text=labels["protected"])
    url = EDITOR + "?lang=" + lang
    if command in ("/start", "/help"):
        result["text"] = labels[command[1:]]
        result["link_preview_options"] = {"is_disabled": True}
        button = labels["example"]
    elif command.startswith("/") and any(e.get("type") == "bot_command" and e.get("offset") == 0
                                          for e in message.get("entities", [])):
        return dict(result, text=labels["unknown"])
    else:
        try:
            if origin:
                channel = origin.get("chat", {}).get("username")
                if origin.get("type") != "channel" or not channel:
                    raise ValueError
                text = f"t.me/{channel}/{origin['message_id']}"
            key = post_key(text)
        except (ValueError, KeyError):
            if not origin and text.lower().startswith(("https://t.me/c/", "http://t.me/c/", "t.me/c/")):
                return dict(result, text=labels["private_link"])
            try:
                draft = store(message)
            except (OSError, HTTPException):
                return dict(result, text=labels["unavailable"])
            except ValueError:
                return dict(result, text=labels["unsupported"])
            if not draft:
                return {}
            result["text"] = labels["draft"]
            result["reply_markup"] = {"inline_keyboard":[[
                {"text":labels["editor"], "web_app":{"url":url+"&draft="+draft}}
            ]]}
            return result
        if group and not claim(chat["id"], group):
            return {}
        url += "&post=" + key
        username, number = key.split("/")
        title = labels["album"] if group else labels["post"].format(number=number)
        result["text"] = f"@{username} · {title}\n{labels['export']}"
        button = labels["editor"]
    result["reply_markup"] = {"inline_keyboard": [
        [{"text": button, "web_app": {"url": url}}],
        [{"text": labels["browser"], "url": url}],
    ]}
    return result


def webhook(env, reply):
    if env.get("REQUEST_METHOD") != "POST":
        return reply(405, {"error": "invalid"})
    secret = os.environ.get("WEBHOOK_SECRET")
    supplied = env.get("HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN", "")
    if not secret or not hmac.compare_digest(secret.encode(), supplied.encode()):
        return reply(403, {"error": "forbidden"})
    try:
        size = int(env.get("CONTENT_LENGTH") or 0)
        if not 0 < size <= 1_000_000:
            return reply(400, {"error": "invalid"})
        update = json.loads(env["wsgi.input"].read(size))
        return reply(200, editor_reply(update.get("message", {})))
    except (ValueError, KeyError, TypeError, AttributeError):
        return reply(400, {"error": "invalid"})

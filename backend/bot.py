"""Private-chat bot replies returned directly in the Telegram webhook response."""
import hmac
import json
import os

from .telegram import post_key
from .albums import claim

EDITOR = "https://ramazuki.github.io/tg-screener/"


def editor_reply(message):
    chat = message.get("chat", {})
    if chat.get("type") != "private":
        return {}
    group = message.get("media_group_id")
    if group and not claim(chat["id"], group):
        return {}
    result = {"method": "sendMessage", "chat_id": chat["id"]}
    text = message.get("text", "").strip()
    origin = message.get("forward_origin")
    url = EDITOR
    if not origin and text.split("@", 1)[0].split(" ", 1)[0] in ("/start", "/help"):
        result["text"] = "Перешли пост из открытого канала или отправь ссылку на него. Я открою пост в редакторе Teleframe."
    else:
        try:
            if origin:
                channel = origin.get("chat", {}).get("username")
                if origin.get("type") != "channel" or not channel:
                    raise ValueError
                text = f"t.me/{channel}/{origin['message_id']}"
            key = post_key(text)
        except (ValueError, KeyError):
            result["link_preview_options"] = {"is_disabled": True}
            result["text"] = "Нужна ссылка на пост открытого канала, например https://t.me/durov/584. Можно переслать пост с указанием источника."
            return result
        url += "?post=" + key
        username, number = key.split("/")
        title = "Альбом" if group else f"Пост №{number}"
        result["text"] = f"@{username} · {title}\nВыбери оформление и нажми «В чат», чтобы получить PNG здесь."
    result["reply_markup"] = {"inline_keyboard": [
        [{"text": "Открыть редактор", "web_app": {"url": url}}],
        [{"text": "Открыть в браузере", "url": url}],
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

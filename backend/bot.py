"""Private-chat bot replies returned directly in the Telegram webhook response."""
import hmac
import json
import os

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
    url = EDITOR
    if message.get("has_protected_content"):
        return dict(result, text="Это сообщение защищено от пересылки.")
    if not origin and text.split("@", 1)[0].split(" ", 1)[0] in ("/start", "/help"):
        result["text"] = ("Пришли сообщение, перешли пост или отправь публичную ссылку. "
                          "Личные сообщения и разрешённые пересылки из закрытых каналов "
                          "открываются только у тебя в Telegram. Черновик удалится через час.")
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
                return dict(result, text="Перешли сам пост из закрытого канала. Приватная ссылка не даёт доступа к нему.")
            try:
                draft = store(message)
            except (OSError, HTTPException):
                return dict(result, text="Хранилище черновиков временно недоступно. Попробуй позже.")
            except ValueError:
                return dict(result, text="Пришли текст, фото, видео, файл или стикер.")
            if not draft:
                return {}
            result["text"] = ("Черновик доступен только тебе в Telegram в течение часа. "
                              "Оформи сообщение и нажми «В чат», чтобы получить PNG.")
            result["reply_markup"] = {"inline_keyboard":[[
                {"text":"Открыть редактор", "web_app":{"url":EDITOR+"?draft="+draft}}
            ]]}
            return result
        if group and not claim(chat["id"], group):
            return {}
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

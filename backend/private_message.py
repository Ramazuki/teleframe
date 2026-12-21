"""Map a single Bot API message to the minimum data needed by the editor."""
from datetime import datetime, timezone


def spans(text, entities):
    # Bot API offsets count UTF-16 code units, including surrogate pairs.
    raw = text.encode("utf-16-le")
    boundaries = {0, len(raw)}
    styles = []
    for index, entity in enumerate(entities, 1):
        kind = entity["type"]
        if kind not in {"bold", "italic", "custom_emoji", "blockquote", "expandable_blockquote"}:
            continue
        start = 2 * entity["offset"]
        end = start + 2 * entity["length"]
        boundaries.update((start, end))
        styles.append((start, end, kind, entity.get("custom_emoji_id", index)))
    runs = []
    points = sorted(boundaries)
    for start, end in zip(points, points[1:]):
        active = {kind: value for a,b,kind,value in styles if a <= start < b}
        run = [raw[start:end].decode("utf-16-le"), "bold" in active, "italic" in active]
        quote = active.get("blockquote") or active.get("expandable_blockquote")
        if "custom_emoji" in active or quote:
            run.append("custom:" + active["custom_emoji"] if "custom_emoji" in active else None)
        if quote:
            run.append(quote)
        runs.append(run)
    return runs


def attachment(message):
    if photos := message.get("photo"):
        target = 800 if message.get("media_group_id") else 1280
        photo = min(photos, key=lambda p: abs(max(p["width"],p.get("height",0)) - target))
        return {"type":"photo", "file_id":photo["file_id"]}
    for kind in ("video", "video_note", "animation", "sticker", "document", "audio", "voice"):
        if not (item := message.get(kind)):
            continue
        if kind in ("document", "audio", "voice"):
            name = item.get("file_name") or item.get("title") or ("Voice.ogg" if kind == "voice" else "")
            size = item.get("file_size", 0)
            return {"type":"document", "name":name,
                    "size":f"{size/1048576:.1f} MB" if size >= 1048576 else f"{(size+1023)//1024} KB" if size else ""}
        thumb = item.get("thumbnail", {}).get("file_id")
        if kind == "sticker":
            if not (item.get("is_animated") or item.get("is_video")):
                thumb = item["file_id"]
            return {"type":"sticker", "file_id":thumb}
        duration = item.get("duration")
        return {"type":"video", "file_id":thumb,
                "duration":f"{duration//60}:{duration%60:02}" if duration else ""}


def extract(message):
    origin = message.get("forward_origin") or {}
    if origin.get("type") == "hidden_user":
        author = {"first_name":origin.get("sender_user_name")}
    elif origin:
        author = origin.get("sender_user") or origin.get("chat") or origin.get("sender_chat") or {}
    else:
        author = message.get("from") or message["chat"]
    name = author.get("title") or " ".join(filter(None, (author.get("first_name"),author.get("last_name"))))
    timestamp = origin.get("date") or message["date"]
    text = message.get("text") or message.get("caption", "")
    return dict(name=name or "Telegram", username="@"+author["username"] if author.get("username") else "",
                timestamp=datetime.fromtimestamp(timestamp, timezone.utc).isoformat(),
                spans=spans(text, message.get("entities") or message.get("caption_entities", [])),
                attachment=attachment(message), number=message["message_id"])

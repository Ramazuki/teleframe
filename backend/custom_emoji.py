"""Static Telegram emoji thumbnails shared by caption runs and reactions."""
import json
import re
from itertools import islice


def emoji_key(node):
    value = node.get("emoji-id", "")
    if re.fullmatch(r"[0-9]{1,20}", value):
        return "custom:" + value


def thumbnail(key, download):
    try:
        info = json.loads(download(f"https://t.me/i/emoji/{key[7:]}.json"))
        return download(info["thumb"], photo=True)
    except (OSError, ValueError, KeyError, TypeError):
        return None


def schedule(keys, pool, download):
    """Deduplicate per post and bound requests to Telegram's public endpoints."""
    unique = dict.fromkeys(k for k in keys if re.fullmatch(r"custom:[0-9]{1,20}", k))
    return {k: pool.submit(thumbnail, k, download) for k in islice(unique, 10)}

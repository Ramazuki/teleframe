"""One editor link per forwarded album. The public widget supplies every item."""
import hashlib
import json
import os
import threading
import time
from collections import OrderedDict
from urllib.request import Request, build_opener

from .telegram import NoRedirect

TTL = 3600
_seen = OrderedDict()
_lock = threading.Lock()


def claim(chat_id, group_id):
    # No captions, photos or original links in the deduplication store.
    key = "album:" + hashlib.sha256(f"{chat_id}:{group_id}".encode()).hexdigest()
    url = os.getenv("UPSTASH_REDIS_REST_URL", "")
    token = os.getenv("UPSTASH_REDIS_REST_TOKEN")
    if url.startswith("https://") and token:
        req = Request(url, json.dumps(["SET", key, "1", "NX", "EX", TTL]).encode(),
                      {"Authorization": "Bearer " + token, "Content-Type": "application/json"})
        try:
            with build_opener(NoRedirect).open(req, timeout=2) as res:
                data = json.load(res)
                if "result" in data:
                    return data["result"] == "OK"
        except (OSError, ValueError):
            pass
    # Local preview or store unavailable. Only suppress repeats in this process.
    with _lock:
        now = time.monotonic()
        while _seen and next(iter(_seen.values())) <= now:
            _seen.popitem(last=False)
        if key in _seen:
            return False
        _seen[key] = now + TTL
        if len(_seen) > 4096:
            _seen.popitem(last=False)
        return True

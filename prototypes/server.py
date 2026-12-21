"""Loopback-only preview server and public Telegram post reader."""
import base64
import json
import re
from concurrent.futures import ThreadPoolExecutor
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from bs4 import BeautifulSoup, NavigableString

ROOT = Path(__file__).parent / "screener"
POST = re.compile(r"(?:https?://)?t\.me/(?:s/)?([a-z][a-z0-9_]{2,31})/([1-9]\d{0,9})/?(?:[?#].*)?", re.I)


def post_key(link):
    match = POST.fullmatch(link.strip())
    if not match or match[1].lower() in {"share", "joinchat", "addstickers", "proxy"}:
        raise ValueError("invalid")
    return f"{match[1]}/{match[2]}"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def download(url, photo=False):
    if photo and not re.fullmatch(r"https://cdn\d+\.(?:telesco\.pe|telegram-cdn\.org)/file/[\w.=-]+", url):
        raise ValueError("media")
    limit = 6_000_000 if photo else 1_000_000
    with build_opener(NoRedirect).open(Request(url, headers={"Accept-Language": "en"}), timeout=8) as response:
        body = response.read(limit + 1)
        if len(body) > limit:
            raise ValueError("large")
        if not photo:
            return body.decode("utf-8")
        mime = response.headers.get_content_type()
        if mime not in {"image/jpeg", "image/png", "image/webp"}:
            raise ValueError("media")
        return f"data:{mime};base64," + base64.b64encode(body).decode()


def spans(node, bold=False, italic=False):
    for child in node.children:
        if isinstance(child, NavigableString):
            yield [str(child), bold, italic]
        elif child.name == "br":
            yield ["\n", False, False]
        elif "emoji" in child.get("class", []):
            yield [child.get_text(), False, False]
        else:
            yield from spans(child, bold or child.name in ("b", "strong"), italic or child.name in ("i", "em"))


def parse_post(html, key):
    msg = BeautifulSoup(html, "html.parser").select_one(".tgme_widget_message[data-post]")
    if not msg or msg["data-post"].lower() != key.lower():
        raise ValueError("missing")
    def label(selector):
        item = msg.select_one(selector)
        return item.get_text(strip=True) if item else ""

    photos = msg.select(".tgme_widget_message_photo_wrap")
    caption = msg.select_one(".js-message_text")
    if len(photos) > 1 or msg.select("video, .tgme_widget_message_document_wrap, .tgme_widget_message_grouped_wrap") or (not caption and not photos):
        raise ValueError("unsupported")
    image = None
    if photos:
        match = re.search(r"url\(['\"]?([^'\")]+)", photos[0].get("style", ""))
        if not match:
            raise ValueError("media")
        image = match[1]
    avatar = msg.select_one(".tgme_widget_message_user_photo img")
    time = msg.select_one(".tgme_widget_message_date time")
    reactions = []
    for item in msg.select(".tgme_reaction"):
        icon = item.select_one(".emoji, tg-emoji")
        if item.select_one(".icon-telegram-stars"):
            reactions.append(["⭐", item.get_text(strip=True)])
        elif icon:
            label_text = icon.get_text()
            custom_id = icon.get("emoji-id", "")
            if not label_text and re.fullmatch(r"[0-9]{1,20}", custom_id):
                label_text = "custom:" + custom_id
            if label_text:
                reactions.append([label_text, item.get_text().replace(icon.get_text(), "").strip()])
    return dict(name=label(".tgme_widget_message_owner_name") or key.split("/")[0],
                username="@" + msg["data-post"].split("/")[0], key=key,
                avatar=avatar["src"] if avatar else None, image=image,
                spans=list(spans(caption)) if caption else [], reactions=reactions,
                views=label(".tgme_widget_message_views"), timestamp=time.get("datetime") if time else None,
                edited="edited" in label(".tgme_widget_message_meta").lower())


def subscribers(channel):
    html = download("https://t.me/" + channel)
    info = BeautifulSoup(html, "html.parser").select_one(".tgme_page_extra")
    if info:
        count = re.search(r"([0-9][0-9 ,.\u00a0]*[KM]?)\s+subscribers?", info.get_text(), re.I)
        if count:
            return count[1].replace("\xa0", "").replace(" ", "").replace(",", "")
    return ""


def reaction_image(icon):
    """Telegram's widget supplies some reactions only as custom emoji IDs."""
    try:
        info = json.loads(download(f"https://t.me/i/emoji/{icon[7:]}.json"))
        return download(info["thumb"], photo=True)
    except (OSError, ValueError, KeyError, TypeError):
        return None


def load(link):
    key = post_key(link)
    post = parse_post(download(f"https://t.me/{key}?embed=1&mode=tme"), key)
    with ThreadPoolExecutor(6) as pool:
        count = pool.submit(subscribers, key.split("/")[0])
        images = {k: pool.submit(download, post[k], True) for k in ("avatar", "image") if post[k]}
        custom = [icon for icon, _ in post["reactions"] if re.fullmatch(r"custom:[0-9]{1,20}", icon)]
        icons = {icon: pool.submit(reaction_image, icon) for icon in custom[:5]}
        for k, future in images.items():
            post[k] = future.result()
        try:
            post["count"] = count.result()
        except (OSError, ValueError):
            post["count"] = ""
        post["icons"] = {name: data for name, f in icons.items() if (data := f.result())}
        post["reactions"] = [[icon, count] for icon, count in post["reactions"]
                             if icon not in custom or icon in post["icons"]]
    return post


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path != "/api/post":
            return super().do_GET()
        try:
            data = load(parse_qs(url.query).get("url", [""])[0])
            code = 200
        except ValueError as exc:
            code, data = 400, {"error": str(exc)}
        except OSError:
            code, data = 502, {"error": "network"}
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    print("http://127.0.0.1:8765", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()

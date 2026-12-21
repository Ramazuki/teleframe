"""Read public Telegram posts and collect their media."""
import base64
import json
import re
from concurrent.futures import ThreadPoolExecutor
from urllib.request import HTTPRedirectHandler, Request, build_opener

from bs4 import BeautifulSoup, NavigableString

from .attachments import extract
from .custom_emoji import emoji_key, schedule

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


def spans(node, quotes, bold=False, italic=False):
    for child in node.children:
        if isinstance(child, NavigableString):
            yield [str(child), bold, italic]
        elif id(child) in quotes:
            for run in spans(child, quotes, bold, italic):
                yield [*run[:3], run[3] if len(run) > 3 else None, quotes[id(child)]]
        elif child.name == "br":
            yield ["\n", False, False]
        elif child.name == "tg-emoji" and (key := emoji_key(child)):
            yield [child.get_text() or "▫", bold, italic, key]
        elif "emoji" in child.get("class", []):
            yield [child.get_text(), False, False]
        else:
            yield from spans(child, quotes, bold or child.name in ("b", "strong"), italic or child.name in ("i", "em"))


def parse_post(html, key):
    msg = BeautifulSoup(html, "html.parser").select_one(".tgme_widget_message[data-post]")
    if not msg or msg["data-post"].lower() != key.lower():
        raise ValueError("missing")
    def label(selector):
        item = msg.select_one(selector)
        return item.get_text(strip=True) if item else ""

    attachments = extract(msg)
    # The optional fifth field groups styled runs into distinct quote blocks.
    quotes = {id(tag): n for n, tag in enumerate(msg.select("blockquote, .tgme_widget_message_text_quote"), 1)}
    runs = []
    for caption in msg.select(".js-message_text"):
        if caption.find_parent(class_="js-message_text"):
            continue
        if runs:
            runs.append(["\n", False, False])
        runs.extend(spans(caption, quotes))
    if not attachments and (not runs or msg.select_one(".tgme_widget_message_grouped_wrap")):
        raise ValueError("unsupported")
    # Keep the original single-photo response compatible with saved samples.
    image = None
    if len(attachments) == 1 and attachments[0]["type"] == "photo":
        image = attachments.pop()["src"]
    avatar = msg.select_one(".tgme_widget_message_user_photo img")
    time = msg.select_one(".tgme_widget_message_date time")
    reactions = []
    for item in msg.select(".tgme_reaction"):
        icon = item.select_one(".emoji, tg-emoji")
        if item.select_one(".icon-telegram-stars"):
            reactions.append(["⭐", item.get_text(strip=True)])
        elif icon:
            fallback = icon.get_text()
            key_or_text = emoji_key(icon) or fallback
            if key_or_text:
                reaction = [key_or_text, item.get_text().replace(fallback, "").strip()]
                if fallback and key_or_text != fallback:
                    reaction.append(fallback)
                reactions.append(reaction)
    return dict(name=label(".tgme_widget_message_owner_name") or key.split("/")[0],
                username="@" + msg["data-post"].split("/")[0], key=key,
                avatar=avatar["src"] if avatar else None, image=image,
                spans=runs, attachments=attachments, reactions=reactions,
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


def load(link):
    key = post_key(link)
    post = parse_post(download(f"https://t.me/{key}?embed=1&mode=tme"), key)
    with ThreadPoolExecutor(6) as pool:
        count = pool.submit(subscribers, key.split("/")[0])
        images = {k: pool.submit(download, post[k], True) for k in ("avatar", "image") if post[k]}
        previews = {item["src"]: None for item in post["attachments"] if item["src"]}
        for src in previews:
            previews[src] = pool.submit(download, src, True)
        keys = [run[3] for run in post["spans"] if len(run) >= 4 and run[3]]
        keys.extend(r[0] for r in post["reactions"] if r[0].startswith("custom:"))
        icons = schedule(keys, pool, download)
        for k, future in images.items():
            post[k] = future.result()
        for item in post["attachments"]:
            if item["src"]:
                try:
                    item["src"] = previews[item["src"]].result()
                except (ValueError, OSError):
                    if item["type"] == "photo":
                        raise
                    item["src"] = None
        try:
            post["count"] = count.result()
        except (OSError, ValueError):
            post["count"] = ""
        post["icons"] = {name: data for name, f in icons.items() if (data := f.result())}
        reactions = []
        for icon, total, *fallback in post["reactions"]:
            if icon.startswith("custom:") and icon not in post["icons"]:
                if not fallback:
                    continue
                icon = fallback[0]
            reactions.append([icon, total])
        post["reactions"] = reactions
    return post

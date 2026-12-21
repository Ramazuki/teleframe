"""Public widget media in source order. Never request the video or document body."""
import re

SELECTORS = {
    ".tgme_widget_message_document_wrap": "document",
    ".tgme_widget_message_tgsticker": "sticker",
    ".tgme_widget_message_tgsticker_wrap": "sticker",
    ".tgme_widget_message_videosticker": "sticker",
    ".tgme_widget_message_roundvideo_player": "video",
    ".tgme_widget_message_sticker_wrap": "sticker",
    ".tgme_widget_message_sticker": "sticker",
    ".tgme_widget_message_video_player": "video",
    ".tgme_widget_message_video_wrap": "video",
    ".tgme_widget_message_photo_wrap": "photo",
    "video": "video",
}


def background(node):
    match = re.search(r"""url\(['"]?([^'")]+)""", node.get("style", ""))
    return match[1] if match else None


def extract(msg):
    result = []
    seen = set()
    for node in msg.select(", ".join(SELECTORS)):
        if any(id(parent) in seen for parent in node.parents):
            continue
        if node.find_parent(class_="tgme_widget_message_link_preview"):
            continue
        seen.add(id(node))
        kind = next((v for k, v in SELECTORS.items() if k[1:] in node.get("class", [])), "video")
        def label(selector):
            el = node.select_one(selector)
            return el.get_text(strip=True) if el else ""
        item = {"type": kind, "src": None}
        if kind == "document":
            item.update(name=label(".tgme_widget_message_document_title"),
                        size=label(".tgme_widget_message_document_extra"))
        elif kind == "photo":
            item["src"] = background(node)
            if not item["src"]:
                raise ValueError("media")
        elif kind == "video":
            thumb = node.select_one(".tgme_widget_message_video_thumb, .tgme_widget_message_roundvideo_thumb")
            video = node.select_one("video") or node
            item.update(src=(background(thumb) if thumb else None) or video.get("poster") or background(node),
                        duration=label(".message_video_duration, .tgme_widget_message_roundvideo_duration"))
        else:
            img = node.select_one("img, [style*=background], [poster]") or node
            item["src"] = background(img) or img.get("poster") or background(node)
            if not item["src"] and img.name == "img":
                item["src"] = img.get("src")
        result.append(item)
    if len(result) > 10:
        raise ValueError("unsupported")
    return result

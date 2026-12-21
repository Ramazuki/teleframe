"""Touch and viewport regression checks against the local demo. No Telegram requests."""
import struct
from pathlib import Path

from playwright.sync_api import sync_playwright

from tests.preview import preview_server

out = Path(__file__).resolve().parents[1] / "previews"
out.mkdir(exist_ok=True)
sizes = [(320,568), (360,740), (390,844), (412,915), (430,932), (844,390), (568,320)]


def check_bounds(page, width, height):
    page.wait_for_function("""() => {
        const c = document.querySelector("canvas").getBoundingClientRect();
        const v = document.querySelector("#viewport").getBoundingClientRect();
        return c.width > 0 && c.top >= v.top && c.bottom <= v.bottom && c.width <= v.width;
    }""")
    for selector in ("label[for=tiktok]", "label[for=original]", "#save", "#settings", "#load", "#larger", "#fitWidth", "label[for=A]", "label[for=B]"):
        box = page.locator(selector).bounding_box()
        assert box and min(box["width"], box["height"]) >= 44, (selector,box)
        assert 0 <= box["x"] <= width - box["width"] + 1, (selector,box)
        assert 0 <= box["y"] <= height - box["height"] + 1, (selector,box)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def test_phone(browser, engine, width, height, base_url):
    page = browser.new_page(viewport={"width":width, "height":height}, has_touch=True,
                            is_mobile=True, device_scale_factor=2, timezone_id="Europe/Moscow")
    page.set_default_timeout(6000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(base_url)
    page.wait_for_selector("#save:enabled")
    check_bounds(page,width,height)
    preview = page.locator("canvas")
    initial_width = preview.bounding_box()["width"]
    prefix = out / f"mobile-{engine}-{width}"
    if width in (320,390,412,844):
        page.screenshot(path=f"{prefix}-chat.png")
    page.tap("#larger")
    assert preview.bounding_box()["width"] > initial_width
    page.tap("#fitWidth")
    assert page.locator("#viewport").evaluate("v => v.scrollWidth <= v.clientWidth")
    assert preview.bounding_box()["width"] >= initial_width
    page.tap("#fit")
    assert preview.bounding_box()["width"] == initial_width
    page.tap("label[for=B]")
    page.tap("#settings")
    page.tap("label[for=darkblue]")
    page.tap("label[for=views]")
    page.fill("#count","XX")
    assert "XX подписчиков" in preview.get_attribute("aria-label")
    page.locator("#count").blur()
    if width in (390,412):
        page.screenshot(path=f"{prefix}-settings.png")
    page.tap("#done")
    page.wait_for_selector("dialog", state="hidden")
    check_bounds(page,width,height)
    if width in (390,412):
        page.screenshot(path=f"{prefix}-card.png")
    with page.expect_download() as download:
        page.tap("#save")
    assert download.value.suggested_filename.endswith("-B.png")
    assert struct.unpack(">II",download.value.path().read_bytes()[16:24]) == tuple(preview.evaluate("c => [c.width,c.height]"))
    page.tap("button[lang=en]")
    page.tap("#settings")
    assert not page.get_by_role("checkbox",name="Views").is_checked()
    assert page.locator("#darkblue").is_checked()
    page.tap("label[for=subscribers]")
    assert not page.locator("#count").is_visible()
    page.keyboard.press("Escape")
    page.wait_for_selector("dialog",state="hidden")
    page.tap("label[for=A]")
    assert "@durov" in preview.get_attribute("aria-label")
    assert "subscribers" not in preview.get_attribute("aria-label")
    check_bounds(page,width,height)
    if width == 390:
        page.tap("#settings")
        page.set_viewport_size({"width":1024,"height":768})
        page.wait_for_selector("dialog",state="hidden")
        assert page.locator("#views").is_visible() and not page.locator("#views").is_checked()
        page.set_viewport_size({"width":width,"height":height})
        page.wait_for_selector("#settings")
        page.tap("#settings")
        page.tap("#done")
        check_bounds(page,width,height)
    assert not errors, errors
    print(engine, width, height, "OK, preview width", initial_width, flush=True)
    page.close()


if __name__ == "__main__":
    with preview_server() as base_url, sync_playwright() as pw:
        for engine in (pw.chromium, pw.webkit):
            browser = engine.launch()
            for width,height in sizes:
                test_phone(browser,engine.name,width,height,base_url)
            browser.close()

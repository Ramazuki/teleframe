"""Optional browser smoke checks. Run with the preview server already listening."""
import argparse
import struct
from pathlib import Path

from playwright.sync_api import sync_playwright

out = Path(__file__).parent / "previews"
out.mkdir(exist_ok=True)
parser = argparse.ArgumentParser()
parser.add_argument("--live", action="store_true", help="Also request the sample from Telegram")
args = parser.parse_args()
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width":1366,"height":885}, timezone_id="Europe/Moscow")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://127.0.0.1:8765")
    page.wait_for_selector("#save:enabled")
    page.screenshot(path=out / "editor.png")
    if args.live:
        with page.expect_response("**/api/post?*") as request:
            page.locator("#load").click()
        assert request.value.ok, request.value.text()[:150]
        page.wait_for_selector("#load:enabled")
        assert not page.locator("#status").inner_text()
        print("Telegram OK")

    def label():
        return page.locator("canvas").get_attribute("aria-label")

    def pixels():
        return page.locator("canvas").evaluate("c => c.toDataURL()")

    assert page.locator('input[name="layout"]').count() == 2
    assert page.locator("#A").is_checked()
    for k in "AB":
        page.locator(f"label[for={k}]").click()
        assert "@ramazukitg" in label() and "4 подписчика" in label()
        assert label().endswith("какашки))")
        with page.expect_download() as download:
            page.locator("#save").click()
        target = out / (k+".png")
        download.value.save_as(target)
        width, height = struct.unpack(">II", target.read_bytes()[16:24])
        assert width == 1080 and height > 1000
        print(k, width, height)
        original = pixels()
        assert page.get_by_role("checkbox", name="Просмотры").is_checked(timeout=1500)
        for control in ["detail","reactions","views"]:
            page.locator("#"+control).click()
            assert pixels() != original
            page.locator("#"+control).click()
            assert pixels() == original
        page.locator("#count").fill("XX")
        page.locator("button[lang=en]").click()
        assert page.get_by_role("checkbox", name="Views").is_checked()
        assert "XX subscribers" in label()
        page.locator("#subscribers").click()
        assert "@ramazukitg" in label() and "subscribers" not in label()
        page.locator("#subscribers").click()
        page.locator("button[lang=ru]").click()
        page.locator("#count").fill("")
        for theme in ["day","darkblue"]:
            page.locator(f"label[for={theme}]").click()
            assert pixels() != original
        page.locator("label[for=night]").click()
        assert pixels() == original
    page.set_viewport_size({"width":390,"height":844})
    page.wait_for_timeout(150)
    page.screenshot(path=out / "mobile.png", full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("#url").fill("https://t.me/c/123/56")
    page.locator("#load").click()
    assert page.locator("#url").get_attribute("aria-invalid") == "true"
    page.locator("#larger").click()
    assert pixels() == original
    assert not errors, errors
    browser.close()

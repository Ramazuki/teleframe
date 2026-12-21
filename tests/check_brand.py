"""Website branding stays independent of Telegram colors and exported PNGs."""
import json
from pathlib import Path
from urllib.parse import quote

from playwright.sync_api import sync_playwright
from tests.preview import preview_server


def background(page, selector):
    return page.locator(selector).evaluate("el => getComputedStyle(el).backgroundColor")


theme = dict(bg_color='#161622', secondary_bg_color='#252536', text_color='#ffffff',
             hint_color='#acabba', link_color='#db80ec', button_color='#ab50bb',
             button_text_color='#ffffff')
out = Path('previews')
out.mkdir(exist_ok=True)
with preview_server() as base, sync_playwright() as pw:
    for engine in (pw.chromium, pw.webkit):
        browser = engine.launch()
        page = browser.new_page(viewport={'width':390,'height':844}, device_scale_factor=2,
                                has_touch=True, is_mobile=True, color_scheme='light')
        page.goto(base)
        page.wait_for_selector('#save:enabled')
        assert background(page,'#save') == background(page,'#load') == 'rgb(210, 61, 53)'
        assert page.is_visible('header h1 img')
        assert page.is_visible('#options .formats')
        png = page.locator('canvas').evaluate('c => c.toDataURL()')
        page.screenshot(path=out / 'glacier-mobile.png')
        page.tap('#settings')
        page.wait_for_timeout(350)
        assert background(page,'#sheet') == 'rgb(24, 32, 40)'
        page.screenshot(path=out / 'glacier-settings.png')
        page.tap('#done')
        page.wait_for_selector('#sheet',state='hidden')
        page.goto(base+'?lang=ru#tgWebAppPlatform=ios&tgWebAppThemeParams='+quote(json.dumps(theme)))
        page.wait_for_selector('#save:enabled')
        assert page.is_visible('header .formats')
        assert background(page,'#save') == background(page,'#load') == 'rgb(171, 80, 187)'
        assert png == page.locator('canvas').evaluate('c => c.toDataURL()')
        page.screenshot(path=out / 'glacier-telegram.png')
        desktop = browser.new_page(viewport={'width':1366,'height':884})
        desktop.goto(base)
        desktop.wait_for_selector('#save:enabled')
        assert background(desktop,'#save') == 'rgb(210, 61, 53)'
        desktop.screenshot(path=out / 'glacier-desktop.png')
        print(engine.name,'brand OK')
        browser.close()

"""Check the iPhone Telegram settings switch with both touch engines."""
import json
from urllib.parse import quote

from playwright.sync_api import sync_playwright
from tests.preview import preview_server


theme = dict(bg_color='#000000', secondary_bg_color='#080a0f', text_color='#ffffff',
             link_color='#db80ec', button_color='#db80ec', button_text_color='#ffffff')
fixture = dict(name='Пример', username='@example', key='private', private=True,
               count='', views='', reactions=[], timestamp='2026-03-11T12:00:00Z',
               spans=[['Пример текста. ' * 35, False, False]], attachments=[])

with preview_server() as base, sync_playwright() as pw:
    for engine in (pw.webkit, pw.chromium):
        browser = engine.launch()
        page = browser.new_page(viewport={'width':393, 'height':724}, device_scale_factor=3,
                                is_mobile=True, has_touch=True)
        page.route('**/api/draft', lambda r: r.fulfill(json=fixture))
        page.goto(base + '?lang=ru&draft=' + 'a'*64 + '#tgWebAppData=test&tgWebAppPlatform=ios'
                  + '&tgWebAppThemeParams=' + quote(json.dumps(theme)))
        page.wait_for_selector('#save:enabled')
        page.tap('label[for=B]')
        page.tap('#settings')
        page.wait_for_timeout(350)
        switch = page.locator('#detail')
        for checked in [False, True, False]:
            assert switch.is_checked() == checked
            style = switch.evaluate("""el => {
                const s = getComputedStyle(el);
                return [s.width,s.height,s.backgroundPositionY,s.backgroundPositionX,s.backgroundSize];
            }""")
            assert style[:3] == ['42px','24px','50%'], style
            assert style[3] == ('21px' if checked else '3px'), style
            assert style[4] in ('18px', '18px 18px'), style
            if engine.name == 'webkit':
                page.locator('label[for=detail]').screenshot(path=f'previews/ios-switch-{int(checked)}.png')
            page.tap('label[for=detail]')
            page.wait_for_timeout(250)
        print(engine.name, 'switch OK')
        browser.close()

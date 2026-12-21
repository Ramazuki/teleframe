"""Language preference from bot links, Mini App launches and manual switching."""
from playwright.sync_api import sync_playwright
from tests.preview import preview_server

with preview_server() as base, sync_playwright() as pw:
    for engine in (pw.chromium, pw.webkit):
        browser = engine.launch()
        page = browser.new_page(viewport={"width": 375, "height": 780})
        page.set_default_timeout(7000)
        for query, lang, label in [
            ('', 'ru', 'Скачать PNG'),
            ('?lang=en', 'en', 'Download PNG'),
            ('?lang=de#tgWebAppData=test', 'en', 'Send to chat'),
            ('?lang=ru#tgWebAppData=test', 'ru', 'В чат'),
            ('?lang=en#tgWebAppData=test', 'en', 'Send to chat'),
            ('?test=1#tgWebAppPlatform=android', 'en', 'Send to chat'),
            ('?test=2#tgWebAppData=user%3D%257B%2522language_code%2522%253A%2522ru%2522%257D','ru','В чат'),
        ]:
            page.goto(base+query)
            page.wait_for_selector('#save:enabled')
            assert page.inner_text('#save') == label, query
            assert page.get_attribute('html','lang') == lang
            other = 'en' if lang == 'ru' else 'ru'
            page.click(f'button[lang={other}]')
            assert page.get_attribute('html','lang') == other
        print(engine.name, 'language checks OK')
        browser.close()

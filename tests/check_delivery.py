"""Offline Mini App export, with a stub for the authenticated delivery endpoint."""
import base64
from pathlib import Path
from urllib.parse import quote

from playwright.sync_api import sync_playwright
from tests.preview import preview_server, QuietHandler


fixture = dict(name='Teleframe', username='@teleframeapp', key='channel/12',
               count='1200', views='3.2K', reactions=[], attachments=[], spans=[
                   ['Цитата из сообщения', True, False], ['\n', False, False],
                   ['Я бы пожелал человечеству светлого будущего — такого, где мы летаем среди звёзд на кораблях и ', False, False, None, 1],
                   ['исследуем Вселенную.', True, False, None, 1],
                   ['Текст после цитаты.', False, False],
               ])

class UploadHandler(QuietHandler):
    def do_POST(self):
        UploadHandler.png = self.rfile.read(int(self.headers['Content-Length']))
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(b'{"ok":true}')


with preview_server(UploadHandler) as base, sync_playwright() as pw:
    for engine in (pw.chromium, pw.webkit):
        browser = engine.launch()
        page = browser.new_page(viewport={"width": 375, "height": 780})
        page.set_default_timeout(6000)
        page.route('**/api/post?*', lambda r: r.fulfill(json=fixture))
        auth = 'user=%7B%22id%22%3A123%7D&hash=fake'

        page.goto(base + '?lang=ru&post=channel/12#tgWebAppData=' + quote(auth, safe=''))
        page.wait_for_selector('#save:enabled')
        assert page.inner_text('#save') == 'В чат'
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        for variant in 'AB':
            page.click(f'label[for={variant}]')
            for fmt in ('original', 'tiktok'):
                page.click(f'label[for={fmt}]')
                png = base64.b64decode(page.eval_on_selector('canvas', 'c=>c.toDataURL().split(",")[1]'))
                if variant == 'A' and fmt == 'original':
                    Path('previews/quote.png').write_bytes(png)
                    page.screenshot(path='previews/mini-delivery.png')
                with page.expect_request('**/api/send') as request:
                    page.click('#save')
                req = request.value
                assert req.headers['x-telegram-init-data'] == auth
                assert req.headers['content-type'] == 'image/png'
                page.wait_for_selector('#save:enabled')
                assert UploadHandler.png == png, (len(UploadHandler.png), len(png))
                assert 'PNG отправлен' in page.inner_text('#status')
        page.route('**/api/send', lambda r: r.fulfill(status=403, json={'error':'auth'}))
        page.click('#save')
        page.wait_for_selector('#save:enabled')
        assert 'заново' in page.inner_text('#status')
        print(engine.name, 'OK')
        browser.close()

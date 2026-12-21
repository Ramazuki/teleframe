"""Private Mini App launch, both layouts and no fallback to the public example."""
from playwright.sync_api import sync_playwright
from tests.preview import preview_server

draft = 'a' * 64
fixture = dict(name='Закрытый канал', username='', key='private', private=True,
               count='', views='', reactions=[], timestamp='2026-12-21T11:00:00Z',
               spans=[['Планы на выходные',True,False],['\n',False,False],
                      ['Встречаемся в субботу у катка. Возьмите термос с чаем!',False,False,None,1]],
               attachments=[dict(type='document',name='Маршрут.pdf',size='158 KB')])

with preview_server() as base, sync_playwright() as pw:
    for engine in (pw.chromium, pw.webkit):
        browser = engine.launch()
        page = browser.new_page(viewport={'width':390,'height':844})
        page.set_default_timeout(6000)
        requests = []
        page.on('request',lambda r:requests.append(r.url))
        page.route('**/api/draft',lambda r:r.fulfill(json=fixture))
        page.route('**/api/send',lambda r:r.fulfill(json={'ok':True}))
        url = base+'?lang=ru&draft='+draft
        page.goto(url)
        page.wait_for_selector('#status:not(:empty)')
        assert page.is_disabled('#save')
        assert not any('/api/draft' in r for r in requests)
        with page.expect_request('**/api/draft') as request:
            page.goto(url+'&launch=1#tgWebAppData=test')
        assert request.value.post_data == draft and request.value.headers['x-telegram-init-data']=='test'
        page.wait_for_selector('#save:enabled')
        assert page.input_value('#url')=='Личный черновик'
        assert page.is_hidden('#subscribers') and page.is_hidden('#views')
        for variant in 'AB':
            page.click(f'label[for={variant}]')
            for fmt in ('original','tiktok'):
                page.click(f'label[for={fmt}]')
                assert page.is_enabled('#save')
                label = page.get_attribute('canvas','aria-label')
                assert label.startswith('Закрытый канал') and '@' not in label
                assert 'термос' in label
                if fmt=='original':
                    page.screenshot(path=f'previews/private-{variant}.png')
                page.click('#save')
                page.wait_for_selector('#save:enabled')
                assert 'отправлен' in page.inner_text('#status')
        assert not any('sample.json' in r or '/api/post' in r for r in requests)
        assert 'термос' not in page.evaluate('JSON.stringify(localStorage)')
        page.route('**/api/draft',lambda r:r.fulfill(status=404,json={'error':'expired'}))
        page.click('#load')
        page.wait_for_selector('#load:enabled')
        assert page.is_disabled('#save') and not page.get_attribute('canvas','aria-label')
        print(engine.name, 'draft checks OK')
        browser.close()

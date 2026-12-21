"""Offline gallery export checks. Run with uv run --group browser -m tests.check_attachments."""
import base64
import struct
from pathlib import Path

from playwright.sync_api import sync_playwright
from tests.preview import preview_server


def image(name):
    raw = (Path(__file__).parents[1] / 'web/assets' / name).read_bytes()
    return 'data:image/png;base64,' + base64.b64encode(raw).decode()


items = [
    dict(type='photo', src=image('fire.png')),
    dict(type='video', src=image('star.png'), duration='0:13'),
    dict(type='sticker', src=image('cigarette.png')),
    dict(type='document', name='long-'*20+'.mp4', size='26.2 MB'),
    dict(type='video', src=None),
]
fixture = dict(name='Channel', username='@channel', key='channel/12', spans=[['Caption',False,False]],
               reactions=[], attachments=items)

with preview_server() as base, sync_playwright() as pw:
    for engine in (pw.chromium, pw.webkit):
        browser = engine.launch()
        page = browser.new_page()
        page.set_default_timeout(6000)
        page.route('**/api/post?*', lambda r: r.fulfill(json=fixture))
        page.add_init_script('''window.labels=[];window.images=[];
            const ctx=CanvasRenderingContext2D.prototype, fill=ctx.fillText, draw=ctx.drawImage;
            ctx.fillText=function(s,...args){labels.push(s);return fill.call(this,s,...args)};
            ctx.drawImage=function(i,...args){if(i.src) images.push(i.src);return draw.call(this,i,...args)};''')
        page.goto(base + '?post=channel/12')
        page.wait_for_selector('#save:enabled')
        for variant in ('A','B'):
            page.click(f'label[for={variant}]')
            for fmt in ('tiktok','original'):
                page.evaluate('labels=[];images=[]')
                page.click(f'label[for={fmt}]')
                labels = page.evaluate('labels')
                assert {'Caption','0:13','Видео','26,2 МБ'} <= set(labels), labels
                assert any(s.endswith('….mp4') for s in labels)
                assert [i['src'] for i in items[:3]] == page.evaluate("images.filter(s=>s.startsWith('data:image/png'))")
                with page.expect_download() as dl:
                    page.click('#save')
                w,h = struct.unpack('>II',dl.value.path().read_bytes()[16:24])
                assert w==1080 and (fmt=='original' or h==1920)
        print(engine.name, 'attachment exports OK')
        browser.close()

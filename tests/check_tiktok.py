"""Offline geometry, export and mobile checks against the local editor."""
from pathlib import Path
from playwright.sync_api import sync_playwright

from tests.preview import preview_server

out = Path(__file__).resolve().parents[1] / 'previews'
out.mkdir(exist_ok=True)
with preview_server() as base_url, sync_playwright() as pw:
    for engine in (pw.chromium, pw.webkit):
        browser = engine.launch()
        page = browser.new_page(viewport=dict(width=1366,height=960),timezone_id='Europe/Moscow')
        page.set_default_timeout(5000)
        page.goto(base_url)
        page.wait_for_selector('#save:enabled')
        def vertical_margins():
            return [page.input_value(f'input[name={side}]') for side in ('top','bottom')]
        assert vertical_margins() == ['312','248']
        page.evaluate('''localStorage.setItem('tg-screener.export.v1', JSON.stringify({
          format:'tiktok', margins:{top:240,bottom:320,left:48,right:160}
        }))''')
        page.reload()
        page.wait_for_selector('#save:enabled')
        assert page.is_checked('#tiktok') and vertical_margins() == ['312','248']
        assert page.locator('canvas').evaluate('c=>c.width===1080 && c.height===1920')
        def download():
            with page.expect_download(timeout=30000) as d:
                page.click('#save')
            return d.value.path().read_bytes()

        # A viewBox alone can resolve to a 300x150 viewport in embedded browsers.
        assert page.evaluate('''async () => {
          const {resources} = await import('./render.js');
          const {pattern} = await resources();
          if (pattern.naturalWidth!==1440 || pattern.naturalHeight!==2960) return false;
          const ctx = document.querySelector('canvas').getContext('2d');
          return [0,440,880].every(x => {
            const pixels = ctx.getImageData(x,0,200,200).data;
            return pixels.some((v,i) => i%4===0 && v!==pixels[0]);
          });
        }''')
        clean = download()
        page.click('#simulate')
        assert page.is_visible('#guide') and clean == download()
        if engine.name=='chromium':
            (out/'tiktok.png').write_bytes(clean)
            page.screenshot(path=out/'tiktok-editor.png')
            page.locator('#frame').screenshot(path=out/'tiktok-guide.png')
            page.click('label[for=B]')
            (out/'tiktok-B.png').write_bytes(download())
        page.click('summary')
        page.fill('input[name=top]','286')
        page.reload()
        page.wait_for_selector('#save:enabled')
        assert page.is_checked('#tiktok') and page.input_value('input[name=top]')=='286'
        page.click('summary')
        page.click('#restore')
        assert vertical_margins() == ['312','248']
        page.set_viewport_size(dict(width=390,height=844))
        page.click('#settings')
        page.click('#simulate')
        page.click('#done')
        page.wait_for_selector('#sheet',state='hidden')
        assert page.is_visible('#guide')
        if engine.name=='chromium':
            page.screenshot(path=out/'tiktok-mobile.png')
        print(engine.name, page.evaluate("""async () => {
          const {render,resources} = await import('./render.js');
          const {tiktok,defaults} = await import('./tiktok.js');
          const assets = await resources();
          const canvas = document.createElement('canvas'), ctx = canvas.getContext('2d');
          let calls=[];
          const fill = ctx.fillText.bind(ctx);
          ctx.fillText = function(value,x,y,...rest) {
            const m = ctx.measureText(value);
            calls.push([value,x-m.actualBoundingBoxLeft,x+m.actualBoundingBoxRight,
                        y-m.actualBoundingBoxAscent,y+m.actualBoundingBoxDescent]);
            fill(value,x,y,...rest);
          };
          let count=0;
          for (const [w,h,words,longName] of [[0,0,2],[0,0,85],[400,400,40],[300,650,8],
            [700,250,10],[0,0,12,true],[300,300,18]]) {
            const image=w?document.createElement('canvas'):null;
            let photo;
            if(image) {
              Object.assign(image,{width:w,height:h,naturalWidth:w,naturalHeight:h});
              const pen=image.getContext('2d');
              pen.fillStyle='#ff00ff';
              pen.fillRect(0,0,w,h);
              ctx.drawImage=function(source,...args) {
                if(source===image) photo=args;
                CanvasRenderingContext2D.prototype.drawImage.call(this,source,...args);
              };
            }
            const p={name:longName?'Длинное название канала '.repeat(5).trim():'Channel',
              username:'@channel',image,spans:[['Hello 🔥',true,false],['\\n\\n',false,false],
                ['text '.repeat(words),false,false],['\\n\\nEND',true,true]],
              views:'102',time:'13:00',date:'21 декабря',reactions:[['🔥','42']]};
            for (const variant of ['A','B']) for(const theme of ['night','day','darkblue']) {
              calls=[];
              photo=null;
              render(canvas,tiktok,p,{variant,theme,margins:defaults,sub:'25 подписчиков',detail:true,reactions:true},assets);
              if(image) {
                const [x,y,width,height]=photo;
                if(photo.length!==4 || Math.abs(width*h/w-height)>0.51)
                  throw Error('Cropped or stretched photo');
                const inset=defaults.left+(variant==='A'?20:4)+3;
                for(const px of [inset,1080-defaults.right-(inset-defaults.left)]) {
                  const [r,g,b]=ctx.getImageData(px,2*y+height,1,1).data;
                  if(r<250 || g>5 || b<250) throw Error('Empty photo margin '+variant);
                }
              }
              const invalid=calls.filter(([v,l,r,t,b])=>l<24||r>460||t<defaults.top/2||b>(1920-defaults.bottom)/2);
              if((variant==='A' && !calls.some(t=>t[0]===p.date)) || invalid.length || !calls.some(t=>t[0]==='END') || !calls.some(t=>t[0]==='@channel')
                || !calls.some(t=>t[0].startsWith(p.name.split(' ')[0])))
                throw Error(JSON.stringify({w,words,variant,invalid}));
              count++;
            }
          }
          return count;
        }"""), "geometry checks")
        page.route('**/assets/sample.json',lambda route: route.fulfill(json={
            'name':'Long post','username':'@channel','key':'channel/1','reactions':[],
            'spans':[['long text '*280,False,False]]}))
        page.reload()
        page.wait_for_selector('#warning')
        assert page.is_disabled('#save')
        page.click('label[for=original]')
        assert page.is_enabled('#save')
        browser.close()

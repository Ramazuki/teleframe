import {attachmentLayout, paintAttachments} from './attachments.js';
// Base colors from the Android day, darkblue and night .attheme files.
const themes = {
  night: {bg:'#0f0f10', card:'#1f2123', header:'#232326', ink:'#fafafa', muted:'#a7aaae', accent:'#79c4fc', chip:'#2b3945', dateBg:'#313335', dateInk:'#fff', pattern:'#fff'},
  darkblue: {bg:'#151e27', card:'#232e3b', header:'#242d39', ink:'#fafafa', muted:'#a4b7ca', accent:'#79c4fc', chip:'#30475d', dateBg:'#354251', dateInk:'#fff', pattern:'#91b5dc'},
  day: {bg:'#fff', card:'#f0f0f0', header:'#fff', ink:'#15191d', muted:'#646e79', accent:'#127aca', chip:'#d9e8f5', dateBg:'#e4edf4', dateInk:'#355570', pattern:'#57778e'}
};

export async function picture(src) {
  if (!src) return null;
  const image = new Image();
  image.src = src;
  await image.decode();
  return image;
}

export async function resources() {
  const [pattern, fire, cigarette, star] = await Promise.all([
    picture('assets/pattern.svg?v=2'), picture('assets/fire.png'), picture('assets/cigarette.png'), picture('assets/star.png'),
    ...[400,500,700].map(w => document.fonts.load(w + ' 20px Roboto', 'ЯA'))
  ]);
  return {pattern, icons:{'🔥':fire,'🚬':cigarette,'⭐':star}};
}

function wallpaper(ctx, c, height, image) {
  const tile = document.createElement('canvas');
  tile.width = 1080;
  tile.height = 2220;
  const pen = tile.getContext('2d');
  pen.drawImage(image, 0, 0, tile.width, tile.height);
  pen.globalCompositeOperation = 'source-in';
  pen.fillStyle = c.pattern;
  pen.fillRect(0,0,tile.width,tile.height);
  ctx.fillStyle = c.bg;
  ctx.fillRect(0,0,540,height);
  ctx.globalAlpha = c.bg === '#fff' ? 0.14 : 0.16;
  for (let y=0; y<height; y+=1110) ctx.drawImage(tile,0,y,540,1110);
  ctx.globalAlpha = 1;
}

// Keep word boundaries across Telegram formatting tags. Split exceptionally long words only.
function lines(spans, width, measure, icons, size) {
  const rows = [];
  let row = [], word = [], advance = 0, space = 0;
  function newline() {
    rows.push(row);
    row = [];
    advance = space = 0;
  }
  function flush() {
    if (!word.length) return;
    if (advance + space + word.reduce((sum,t) => sum + t.width,0) > width && row.length) newline();
    advance += space;
    space = 0;
    for (const token of word) {
      const parts = token.width <= width ? [token] : Array.from(token.value, value =>
        ({...token,value,width:measure(value,token.bold,token.italic)}));
      for (const part of parts) {
        if (advance + part.width > width && row.length) newline();
        row.push({...part,x:advance});
        advance += part.width;
      }
    }
    word = [];
  }
  for (const [run,bold,italic,key] of spans) {
    if (key && Object.hasOwn(icons,key)) {
      word.push({value:run,icon:icons[key],width:size});
      continue;
    }
    for (const value of run.match(/\n|[^\S\n]+|[^\s]+/gu) || []) {
      if (/^\s/u.test(value)) {
        flush();
        if (value === '\n') newline();
        else if (row.length) space += measure(value,bold,italic);
      } else word.push({value,bold,italic,width:measure(value,bold,italic)});
    }
  }
  flush();
  if (row.length) newline();
  return rows;
}

export function render(canvas, layout, p, opts, assets) {
  const ctx = canvas.getContext('2d');
  const c = themes[opts.theme];
  let painting = false;
  function font(size, weight, italic=false) {
    ctx.font = (italic ? 'italic ' : '') + weight + ' ' + size + 'px Roboto, Arial, sans-serif';
  }
  function fit(value,size,weight) {
    font(size,weight);
    return ctx.measureText(value).width;
  }
  function text(value,x,y,size,weight,color,align='left',maxWidth=540) {
    if (!painting) return;
    font(size,weight);
    ctx.textAlign = align;
    ctx.textBaseline = 'middle';
    ctx.fillStyle = color;
    ctx.fillText(value,x,y,maxWidth);
  }
  function byline(x,y,width,size,centered=false) {
    if (!painting) return;
    const suffix = opts.sub ? ' · ' + opts.sub : '';
    const handleWidth = Math.min(fit(p.username,size,500), suffix ? width * .65 : width);
    const subWidth = Math.min(fit(suffix,size,400),width-handleWidth);
    const start = centered ? x + (width-handleWidth-subWidth)/2 : x;
    text(p.username,start,y,size,500,c.accent,'left',handleWidth);
    if (suffix) text(suffix,start+handleWidth,y,size,400,c.muted,'left',subWidth);
  }
  function path(x,y,w,h,r) {
    ctx.beginPath();
    ctx.roundRect(x,y,w,h,r);
  }
  function box(x,y,w,h,r,color) {
    if (!painting) return;
    path(x,y,w,h,r);
    ctx.fillStyle = color;
    ctx.fill();
    if (color === c.header || color === c.card) {
      ctx.strokeStyle = opts.theme === 'day' ? '#00000010' : '#ffffff0d';
      ctx.lineWidth = 0.8;
      ctx.stroke();
    }
  }
  function avatar(x,y,r) {
    if (!painting) return;
    if (!p.avatar) {
      box(x-r,y-r,2*r,2*r,r,c.accent);
      return text(Array.from(p.name)[0],x,y,r,700,c.bg,'center');
    }
    ctx.save();
    path(x-r,y-r,2*r,2*r,r);
    ctx.clip();
    ctx.drawImage(p.avatar,x-r,y-r,2*r,2*r);
    ctx.restore();
  }
  function media(x,y,w,r,draw=true,frameWidth=w,limit=Infinity) {
    if (p.attachments?.length) {
      const {rows,height} = attachmentLayout(p.attachments,w,limit);
      if (draw && painting) {
        ctx.save();
        path(x,y,w,height,r);
        ctx.clip();
        paintAttachments({ctx,c,text,box,fit,lang:opts.lang},rows,x,y,w);
        ctx.restore();
      }
      return height;
    }
    if (!p.image) return 0;
    const h = Math.round(p.image.naturalHeight * w / p.image.naturalWidth);
    if (draw && painting) {
      ctx.save();
      const side = (frameWidth-w)/2;
      path(x-side,y,frameWidth,h,r);
      ctx.clip();
      // Extend only edge colours behind portrait/square media. Downsampling the
      // edges first avoids mirrored faces and works without canvas filter support.
      if (side>0) {
        const edge = document.createElement('canvas');
        edge.width = 1;
        edge.height = 16;
        const pen = edge.getContext('2d');
        const {naturalWidth:iw,naturalHeight:ih} = p.image;
        const strip = Math.max(1,Math.round(iw*0.035));
        for (const right of [false,true]) {
          pen.clearRect(0,0,1,16);
          pen.drawImage(p.image,right?iw-strip:0,0,strip,ih,0,0,1,16);
          ctx.drawImage(edge,right?x+w-0.5:x-side,y,side+0.5,h);
        }
      }
      ctx.drawImage(p.image,x,y,w,h);
      ctx.restore();
    }
    return h;
  }
  const paragraphs = new Map();
  function paragraph(x,y,width,size,leading,draw=true) {
    const key = [width,size,leading].join('/');
    if (!paragraphs.has(key)) {
      const blocks = [];
      for (const run of p.spans) {
        const quote = run[4];
        if (!blocks.length || blocks.at(-1).quote !== quote) blocks.push({quote,runs:[]});
        blocks.at(-1).runs.push(run);
      }
      const measure = (value,bold,italic) => {
        font(size,bold?700:400,italic);
        return Object.hasOwn(assets.icons,value) ? size : ctx.measureText(value).width;
      };
      for (const block of blocks) {
        const available = block.quote ? width-40 : width;
        block.rows = lines(block.runs,available,measure,assets.icons,size);
        block.height = block.rows.reduce((h,row) => h + rowHeight(row),0);
      }
      paragraphs.set(key,blocks);
    }
    function rowHeight(row) {
      return row.length ? leading : Math.round(leading*0.7);
    }
    let h = 0;
    for (const {quote,rows,height} of paragraphs.get(key)) {
      if (!rows.length) continue;
      if (quote) {
        if (h) h += 7;
        if (draw && painting) {
          box(x,y+h,width,height+14,7,c.chip);
          box(x,y+h,4,height+14,2,c.accent);
          text('”',x+width-13,y+h+17,25,700,c.accent,'center');
        }
        h += 7;
      }
      const left = x + (quote ? 13 : 0);
      for (const row of rows) {
        if (draw && painting) {
          ctx.fillStyle = c.ink;
          ctx.textBaseline = 'alphabetic';
          ctx.textAlign = 'left';
          for (const t of row) {
            if (t.icon || Object.hasOwn(assets.icons,t.value)) {
              ctx.drawImage(t.icon || assets.icons[t.value],left+t.x,y+h+1,size,size);
            } else {
              font(size,t.bold?700:400,t.italic);
              ctx.fillText(t.value,left+t.x,y+h+(leading+size*0.69)/2);
            }
          }
        }
        h += rowHeight(row);
      }
      if (quote) h += 12;
    }
    return h;
  }
  function footer(x,y,w,draw=true) {
    const stamp = [opts.margins && opts.variant === "B" && p.date, p.views, p.edited && (opts.lang==='ru'?'изм.':'edited'), p.time].filter(Boolean).join('  ');
    const metaWidth = fit(stamp,14,400) + (p.views ? 22 : 0);
    let offset = 0, top = 0;
    for (const [icon,count] of opts.reactions ? p.reactions : []) {
      const size = fit(count,15,500)+41;
      if (offset+size>w) { top+=36; offset=0; }
      if (draw && painting) {
        box(x+offset,y+top,size,31,16,c.chip);
        if (Object.hasOwn(assets.icons,icon)) ctx.drawImage(assets.icons[icon],x+offset+8,y+top+5,21,21);
        else text(icon,x+offset+18,y+top+16,18,400,c.ink,'center',21);
        text(count,x+offset+32,y+top+16,15,500,c.accent);
      }
      offset += size+5;
    }
    if (offset+metaWidth>w) { top+=36; offset=0; }
    const h = top + (offset ? 31 : 19);
    if (draw && painting) {
      const cy = y+h-10;
      text(stamp,x+w,cy,14,400,c.muted,'right');
      if (p.views) {
        ctx.save();
        ctx.translate(x+w-metaWidth+8,cy);
        ctx.fillStyle=c.muted;
        ctx.beginPath();
        ctx.moveTo(-9,0);
        ctx.quadraticCurveTo(0,-12,9,0);
        ctx.quadraticCurveTo(0,12,-9,0);
        ctx.fill();
        for (const [r,color] of [[3.8,c.card],[2.3,c.muted]]) {
          ctx.beginPath(); ctx.arc(0,0,r,0,2*Math.PI); ctx.fillStyle=color; ctx.fill();
        }
        ctx.restore();
      }
    }
    return h;
  }
  const g = {ctx,p,c,opts,box,avatar,text,byline,paragraph,media,footer,fit};
  const height = layout(g);
  if (height>8000) throw new RangeError('large');
  canvas.width = 1080;
  canvas.height = height * 2;
  ctx.scale(2,2);
  wallpaper(ctx,c,height,assets.pattern);
  painting = true;
  layout(g);
}

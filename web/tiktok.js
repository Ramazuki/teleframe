// Configuration and overlay coordinates use final PNG pixels. Canvas helpers draw at 2x.
export const defaults = {top:312, bottom:248, left:48, right:160};
export const limits = {top:500, bottom:640, left:220, right:320};

function wrap(value, width, measure) {
  const rows = [];
  let row = '';
  for (const word of value.split(/\s+/)) {
    if (row && measure(row+' '+word)>width) {
      rows.push(row);
      row = '';
    }
    if (measure(word) <= width) {
      row += (row ? ' ' : '') + word;
    } else {
      for (const letter of word) {
        if (row && measure(row+letter)>width) {
          rows.push(row);
          row = '';
        }
        row += letter;
      }
    }
  }
  if (row) rows.push(row);
  return rows;
}

export function tiktok({p,c,opts,fit,box,avatar,text,paragraph,media,footer}) {
  const {left,right,top,bottom} = opts.margins;
  const chat = opts.variant === 'A';
  const x = left/2+2, w = (1080-left-right)/2-4, available = (1920-top-bottom)/2-4;
  const titleWidth = w-82;
  const names = wrap(p.name,titleWidth,v=>fit(v,23,700));
  const handles = wrap(p.username,titleWidth,v=>fit(v,17,500));
  const suffix = opts.sub ? ' · '+opts.sub : '';
  const withCount = handles.length === 1 && fit(p.username,17,500)+fit(suffix,15,400)<=titleWidth;
  const header = 20 + names.length*27 + handles.length*21;
  const date = chat && opts.detail ? p.date : null;
  const captionFirst = !chat && opts.detail && p.spans.length && (p.image || p.attachments?.length);
  const bodyX = x+(chat?8:0), width = w-(chat?16:0);
  const tx = bodyX+12, tw = width-24;
  const meta = footer(tx,0,tw,false);
  const imageWidth = width-6;
  const natural = media(0,0,imageWidth,0,false);

  // Try normal and compact spacing before fitting the photo, then reduce type.
  function measure(size, gap) {
    const leading = Math.ceil(size*1.22);
    const caption = paragraph(tx,0,tw,size,leading,false);
    const separation = chat ? gap+(date ? 26+gap : 0) : 0;
    const fixed = header+separation+caption+meta+gap*2+8+(natural && caption ? gap : 0);
    return {size,leading,caption,separation,fixed,gap};
  }
  let plan = measure(19,12);
  if (plan.fixed+natural > available) plan = measure(19,7);
  // For a large caption, reclaim a line or two before the photo becomes a thumbnail.
  if (natural && available-plan.fixed < natural*0.78 && plan.caption) {
    const compact = measure(18,7);
    if (compact.fixed < plan.fixed) plan = compact;
  }
  let minPhoto = Math.min(natural,140);
  if (p.attachments?.length) {
    for (let size=plan.size;size>=16;size--) {
      const candidate = size===plan.size ? plan : measure(size,7);
      try {
        minPhoto = media(0,0,imageWidth,0,false,imageWidth,available-candidate.fixed);
        plan = candidate;
        break;
      } catch (error) {
        if (error.message!=='overflow' || size===16) throw error;
      }
    }
  }
  while (plan.fixed+minPhoto>available && plan.size>16) plan = measure(plan.size-1,7);
  const {size,leading,caption,separation,fixed,gap} = plan;
  if (fixed+minPhoto>available) throw new RangeError('overflow');
  const photoW = p.attachments?.length ? imageWidth : natural ? Math.min(imageWidth,(available-fixed)*p.image.naturalWidth/p.image.naturalHeight) : 0;
  const photoH = media(0,0,photoW,0,false,photoW,available-fixed);
  const total = fixed+photoH;
  const y = top/2+2+(available-total)/2;
  const bodyY = y+header+separation;
  if (chat) {
    box(x,y,w,header,Math.min(32,header/2),c.header);
    if (date) {
      const dw = fit(date,15,500)+24;
      box(x+(w-dw)/2,y+header+gap,dw,26,13,c.dateBg);
      text(date,x+w/2,y+header+gap+13,15,500,c.dateInk,'center');
    }
    box(bodyX,bodyY,width,total-header-separation,18,c.card);
  } else {
    box(x,y,w,total,20,c.card);
  }
  avatar(x+34,y+header/2,24);
  let cursor = y+10;
  for (const name of names) {
    text(name,x+68,cursor+13,23,700,c.ink,'left',titleWidth);
    cursor+=27;
  }
  for (const handle of handles) {
    text(handle,x+68,cursor+10,17,500,c.accent,'left',titleWidth);
    if (withCount && suffix) text(suffix,x+68+fit(handle,17,500),cursor+10,15,400,c.muted);
    cursor+=21;
  }
  cursor = bodyY+gap;
  if (captionFirst) {
    paragraph(tx,cursor,tw,size,leading);
    cursor+=caption+gap;
  }
  if (natural) {
    media(bodyX+(width-photoW)/2,cursor,photoW,0,true,width,available-fixed);
    cursor+=photoH+(caption && !captionFirst ? gap : 0);
  }
  if (!captionFirst && caption) {
    paragraph(tx,cursor,tw,size,leading);
    cursor+=caption;
  }
  footer(tx,cursor+gap,tw);
  return 960;
}

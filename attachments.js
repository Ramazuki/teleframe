// Partition consecutive visual media into rows. Keep document labels at a fixed size.
export function attachmentLayout(items, width, limit = Infinity) {
  const rows = [];
  for (let i=0; i<items.length;) {
    const item = items[i];
    if (!item.image) {
      rows.push({file:item, height:66});
      i++;
      continue;
    }
    let end = i+1;
    while (items[end]?.image) end++;
    const cols = end-i > 4 ? 3 : 2;
    const count = Math.ceil((end-i)/cols);
    for (let n=count;n>0;n--) {
      const row = items.slice(i,i+Math.ceil((end-i)/n));
      i += row.length;
      const ratio = row.reduce((sum,a)=>sum+a.image.naturalWidth/a.image.naturalHeight,0);
      const cap = row.length>1 ? width*.72 : row[0].type==='sticker' ? 205 : width*1.25;
      rows.push({row,ratio,height:Math.min(cap,(width-3*(row.length-1))/ratio)});
    }
  }
  const fixed = 3*(rows.length-1) + rows.filter(r=>r.file).length*66;
  const natural = rows.reduce((v,r)=>v+(r.row?r.height:0),0);
  const scale = natural ? Math.min(1,(limit-fixed)/natural) : 1;
  if (limit<fixed || rows.some(r=>r.row && scale*r.height<Math.min(72,r.height))) throw RangeError('overflow');
  for (const r of rows) if (r.row) r.height*=scale;
  return {rows,height:Math.min(limit,Math.ceil(fixed+natural*scale))};
}

export function paintAttachments({ctx,c,text,box,fit,lang},rows,x,y,w) {
  const ru = lang!=='en';
  for (const {file,row,ratio,height:h} of rows) {
    if (file) {
      const labels = ru ? {document:'Файл',video:'Видео',sticker:'Стикер'} :
                           {document:'File',video:'Video',sticker:'Sticker'};
      const name = file.name || labels[file.type];
      const size = file.size || file.duration || '';
      const suffix = name.match(/\.[^.]{1,10}$/u)?.[0] || '';
      const chars = Array.from(name.slice(0,name.length-suffix.length));
      const max = w-86;
      let title = name;
      while (chars.length && fit(title,17,500)>max) {
        chars.pop();
        title = chars.join('')+'…'+suffix;
      }
      box(x+12,y+9,48,48,24,c.accent);
      ctx.save();
      ctx.translate(x+36,y+33);
      ctx.fillStyle=c.card;
      ctx.fill(new Path2D('M-8 -11 H2 L9 -4 V9 Q9 11 7 11 H-7 Q-9 11 -9 9 V-9 Q-9 -11 -8 -11 M1 -9 V-3 H7 Z'),'evenodd');
      ctx.restore();
      text(title,x+72,y+(size?22:33),17,500,c.ink,'left',max);
      if (size) text(ru?size.replace('.',',').replace('KB','КБ').replace('MB','МБ').replace('GB','ГБ'):size,
                     x+72,y+45,15,400,c.muted,'left',max);
    } else {
      let left = x+(w-h*ratio-3*(row.length-1))/2;
      for (const item of row) {
        const width = h*item.image.naturalWidth/item.image.naturalHeight;
        ctx.drawImage(item.image,left,y,width,h);
        if (item.type==='video') {
          const r=Math.min(23,h*.22,width*.22);
          ctx.save();
          ctx.translate(left+width/2,y+h/2);
          box(-r,-r,2*r,2*r,r,'#0008');
          ctx.fillStyle='white';
          ctx.beginPath();
          ctx.moveTo(-r*.28,-r*.45);
          ctx.lineTo(r*.46,0);
          ctx.lineTo(-r*.28,r*.45);
          ctx.fill();
          ctx.restore();
          if (item.duration && width>90 && h>90) {
            const dw=fit(item.duration,13,500)+16;
            box(left+8,y+8,dw,22,11,'#0009');
            text(item.duration,left+16,y+19,13,500,'white');
          }
        }
        left+=width+3;
      }
    }
    y+=h+3;
  }
}

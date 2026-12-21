export function layout({p,c,opts,box,avatar,text,byline,paragraph,media,footer,fit}) {
  const x = 25, y = 25, width = 490, inset = 16;
  const contentX = x + inset;
  const contentWidth = width - 2*inset;
  const photoHeight = media(x,0,width,0,false);
  const captionHeight = paragraph(contentX,0,contentWidth,20,24,false);
  const captionFirst = opts.detail && photoHeight && captionHeight;
  const bodyY = y + 75;
  const captionY = bodyY + (captionFirst || !photoHeight ? 0 : photoHeight + 14);
  const photoY = captionFirst ? captionY + captionHeight + 14 : bodyY;
  const footerY = Math.max(photoY + photoHeight, captionY + captionHeight) + 10;
  const bottom = footerY + footer(contentX,footerY,contentWidth,false) + 12;

  box(x,y,width,bottom-y,22,c.card);
  avatar(contentX+23,y+37,23);
  const headingX = contentX + 58;
  const dateWidth = p.date ? fit(p.date,14,400)+12 : 0;
  text(p.name,headingX,y+(p.username ? 26 : 37),21,700,c.ink,'left',contentWidth-58-dateWidth);
  if (p.date) text(p.date,x+width-inset,y+(p.username ? 26 : 37),14,400,c.muted,'right');
  if (p.username) byline(headingX,y+50,contentWidth-58,16);
  if (photoHeight) media(x,photoY,width,0);
  if (captionHeight) paragraph(contentX,captionY,contentWidth,20,24);
  footer(contentX,footerY,contentWidth);
  return Math.ceil(bottom+y);
}

export function layout({ p, c, opts, box, avatar, text, byline, fit, paragraph, media, footer }) {
  const headerX = 24;
  const headerY = 12;
  const headerWidth = 492;
  const headerHeight = 62;

  box(headerX, headerY, headerWidth, headerHeight, 31, c.header);
  avatar(headerX + 33, headerY + 31, 25);
  text(p.name, headerX + 69, headerY + (p.username ? 20 : 31), 23, 700,
    c.ink, 'left', headerWidth - 86);
  if (p.username) byline(headerX + 69, headerY + 43, headerWidth - 86, 16);

  let cardY = headerY + headerHeight + 12;
  if (opts.detail && p.date) {
    const dateWidth = Math.min(456, Math.ceil(fit(p.date, 16, 600)) + 22);
    box((540 - dateWidth) / 2, cardY, dateWidth, 27, 14, c.dateBg);
    text(p.date, 270, cardY + 13.5, 16, 600, c.dateInk, 'center', dateWidth - 12);
    cardY += 38;
  }

  const cardX = 42;
  const cardWidth = 456;
  const contentX = cardX + 11;
  const contentWidth = cardWidth - 22;
  const imageY = cardY + 2;
  const imageHeight = media(cardX + 2, imageY, cardWidth - 4, 17, false);
  const bodyY = cardY + (imageHeight ? imageHeight + 13 : 11);
  const bodyHeight = paragraph(contentX, bodyY, contentWidth, 20, 25, false);
  const footerY = bodyY + bodyHeight + (bodyHeight ? 8 : 0);
  const footerHeight = footer(contentX, footerY, contentWidth, false);
  const cardBottom = footerY + footerHeight + 9;

  box(cardX, cardY, cardWidth, cardBottom - cardY, 20, c.card);
  if (imageHeight) {
    media(cardX + 2, imageY, cardWidth - 4, 17);
  }
  paragraph(contentX, bodyY, contentWidth, 20, 25);
  footer(contentX, footerY, contentWidth);

  return Math.ceil(cardBottom + 12);
}

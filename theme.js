// Only accept the palette from the Telegram launch fragment. It is not identity data.
const params = new URLSearchParams(location.hash.slice(1));
let theme;
try { theme = JSON.parse(params.get('tgWebAppThemeParams')); } catch {}
if (theme && typeof theme === 'object') {
  const root = document.documentElement;
  for (const key of ['bg_color','secondary_bg_color','text_color','hint_color','button_color','button_text_color','link_color','destructive_text_color']) {
    const value = theme[key];
    if (typeof value === 'string' && /^#[0-9a-f]{6}$/i.test(value)) {
      root.style.setProperty('--tg-theme-' + key.replaceAll('_','-'), value);
    }
  }
  if (root.style.getPropertyValue('--tg-theme-bg-color')) root.classList.add('telegram');
}
if (!params.has('tgWebAppData') && !params.has('tgWebAppPlatform') && !document.documentElement.classList.contains('telegram')) {
  document.documentElement.classList.add('site');
}

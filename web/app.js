import { tiktok, defaults, limits } from './tiktok.js?v=attachments1';
import { layout as A } from './A/layout.js?v=draft1';
import { layout as B } from './B/layout.js?v=draft1';
import { picture, render, resources } from './render.js?v=quotes1';

const layouts = {A,B};
const detail = { A:true, B:false };
const $ = id => document.getElementById(id);
const choice = name => document.querySelector('input[name="'+name+'"]:checked').value;
const canvas = document.querySelector('canvas');
const launch = new URLSearchParams(location.hash.slice(1));
const initData = launch.get('tgWebAppData');
const miniApp = launch.has('tgWebAppData') || launch.has('tgWebAppPlatform');
let sending = false;
const draft = new URLSearchParams(location.search).get('draft');
const labels = {
  draft:['Личный черновик','Private draft'], refresh:['Обновить черновик','Refresh draft'],
  expired:['Черновик недоступен. Перешлите сообщение боту ещё раз.','Draft unavailable. Forward the message to the bot again.'],
  unavailable:['Черновик временно недоступен. Попробуйте позже.','Draft temporarily unavailable. Try again later.'],
  privateLarge:['PNG больше 4,4 МБ. Попробуйте формат TikTok.','PNG exceeds 4.4 MB. Try TikTok format.'],
  send:['В чат','Send to chat'], sending:['Отправляю…','Sending…'],
  sent:['PNG отправлен в чат с ботом.','PNG sent to the bot chat.'],
  auth:['Откройте редактор заново через бота.','Reopen the editor from the bot.'],
  delivery:['Не удалось подтвердить отправку. Проверьте чат с ботом.','Delivery unconfirmed. Check the bot chat.'],
  tooBig:['PNG больше 4,4 МБ. Откройте пост в браузере для скачивания.','PNG exceeds 4.4 MB. Open the post in a browser to download.'],
  format:['Формат экспорта','Export format'], original:['Оригинал','Original'],
  simulate:['Показать интерфейс TikTok','Show TikTok interface'],
  safe:['Безопасные отступы, px','Safe margins, px'], restore:['Сбросить отступы','Reset margins'],
  top:['Сверху','Top'], bottom:['Снизу','Bottom'], left:['Слева','Left'], right:['Справа','Right'],
  navigation:['Подписки     Рекомендации','Following     For You'],
  videoTitle:['Заголовок публикации','Post title'], description:['Описание публикации  #тема','Post description  #topic'],
  overflow:['Пост не помещается без обрезки. Показан оригинал. Уменьшите отступы, выберите «Оригинал» или разделите пост на несколько изображений для карусели.', 'Post too long to fit. Showing the original. Reduce margins, choose Original or split the post into carousel images.'],
  range:['Проверьте значения отступов.', 'Check the margin values.'],
  url:['Ссылка на пост','Post link'], layout:['Оформление поста','Post style'], A:['Чат','Chat'], B:['Карточка','Card'],
  theme:['Цветовая тема','Color theme'], night:['Ночь','Night'], darkblue:['Сумерки','Tinted'], day:['День','Day'],
  reactions:['Реакции','Reactions'], views:['Просмотры','Views'],
  subscribers:['Подписчики','Subscribers'], number:['Вместо числа','Replace count'],
  settings:['Настройки','Settings'], done:['Готово','Done'], viewport:['Предпросмотр','Preview'],
  save:['Скачать PNG','Download PNG'], load:['Загрузить пост','Load post'], smaller:['Уменьшить','Zoom out'],
  larger:['Увеличить','Zoom in'], fit:['Вписать в окно','Fit to window'], fitWidth:['По ширине','Fit to width'],
  detailA:['Дата публикации','Publication date'], detailB:['Текст над фото','Caption above photo'],
  invalid:['Вставьте ссылку вида https://t.me/channel/123','Enter a link like https://t.me/channel/123'],
  network:['Не удалось загрузить пост из Telegram. Повторите попытку.','Could not reach Telegram. Try again.'],
  missing:['Пост недоступен. Проверьте ссылку и доступ к каналу.','Post unavailable. Check the link and channel access.'],
  api:['Для новых ссылок нужен Python-сервис.','New links require the Python service.'],
  unsupported:['Не удалось прочитать этот тип вложения.','Unsupported attachment.'],
  large:['Пост слишком большой для экспорта.','This post is too large to export.'],
  media:['Не удалось получить изображение.','Could not load the image.'],
  loading:['Загружаю пост…','Loading post…'], sample:['Сохранённый пример','Saved sample'],
  unknown:['Не указано','Unknown'], error:['Не удалось создать PNG.','Could not create PNG.']
};
function initialLanguage() {
  let code = new URLSearchParams(location.search).get('lang');
  if (code === null && !miniApp) return 'ru';
  if (code === null && initData) {
    // A display preference only. The server verifies identity independently.
    try { code = JSON.parse(new URLSearchParams(initData).get('user'))?.language_code; } catch {}
  }
  return /^ru(?:-|$)/i.test(code || '') ? 'ru' : 'en';
}
let lang = initialLanguage();
let variant = 'A', post, assets, zoom, status = '';
const tr = key => labels[key][Number(lang==='en')];
const sampleLink = $('url').value;
const endpoint = document.querySelector('meta[name=post-api]')?.content || './api/post';
const staticDemo = endpoint === 'demo' || location.hostname.endsWith('.github.io') && endpoint === './api/post';

const storageKey = 'tg-screener.export.v1';
let saved;
try { saved = JSON.parse(localStorage.getItem(storageKey)); } catch {}
// Move only the untouched legacy preset. Keep manual settings across reloads.
const oldPreset = {top:240,bottom:320,left:48,right:160};
if (!saved?.presetVersion && Object.entries(oldPreset).every(([side,n]) => saved?.margins?.[side] === n)) {
  saved.margins = defaults;
}
if (saved?.format === 'tiktok') $('tiktok').checked = true;
const fields = {};
for (const [side,initial] of Object.entries(defaults)) {
  const label = document.createElement('label');
  const title = document.createElement('span');
  title.dataset.label = side;
  const input = document.createElement('input');
  const n = saved?.margins?.[side];
  Object.assign(input,{type:'number', inputMode:'numeric', name:side, min:0, max:limits[side], required:true,
    value:Number.isInteger(n) && n>=0 && n<=limits[side] ? n : initial});
  label.append(title,input);
  $('margins').append(label);
  fields[side] = input;
}
function marginsFor(format) {
  const margins = {};
  for (const [side,input] of Object.entries(fields)) {
    if (!input.validity.valid) return null;
    margins[side] = input.valueAsNumber;
  }
  try { localStorage.setItem(storageKey,JSON.stringify({format,margins,presetVersion:2})); } catch {}
  return margins;
}
$('restore').onclick = () => {
  for (const side in fields) fields[side].value = defaults[side];
  update();
};

function message(key='') {
  status = key;
  $('status').textContent = key ? tr(key) : '';
  $('status').classList.toggle('error', !!key && !['loading','sample','sent','sending'].includes(key));
  $('url').setAttribute('aria-invalid', String(key==='invalid'));
}

function subscribers(count) {
  if (!$('subscribers').checked || !count) return '';
  const category = /^\d+$/.test(count) ? new Intl.PluralRules(lang).select(Number(count)) : 'other';
  if (/^\d{5,}$/.test(count) && count === post.count) {
    count = new Intl.NumberFormat(lang).format(Number(count));
  }
  const suffix = lang==='ru' ? ({one:'подписчик',few:'подписчика'}[category] || 'подписчиков')
                             : (category==='one'?'subscriber':'subscribers');
  return count + ' ' + suffix;
}

function resize(reset=false, widthOnly=false) {
  const view = $('viewport');
  const pad = 2*parseFloat(getComputedStyle(view).paddingLeft);
  if (reset || !zoom) {
    const fitWidth = (view.clientWidth-pad)/canvas.width;
    zoom = widthOnly ? fitWidth : Math.min(fitWidth,(view.clientHeight-pad)/canvas.height,1);
  }
  canvas.style.width = Math.round(canvas.width*zoom)+'px';
  canvas.style.height = Math.round(canvas.height*zoom)+'px';
  $('fit').textContent = Math.round(zoom*100)+'%';
  $('dimensions').textContent = canvas.width + ' × ' + canvas.height;
  if (reset) { view.scrollLeft = 0; view.scrollTop = 0; }
}

function update(reset=true) {
  const selected = choice('layout');
  if (selected !== variant) {
    variant = selected;
    $('detail').checked = detail[variant];
  }
  detail[variant] = $('detail').checked;
  $('detailLabel').textContent = tr('detail'+variant);
  $('override').hidden = draft !== null || !$('subscribers').checked;
  for (const id of ['subscribers','views','reactions']) $(id).closest('label').hidden = draft !== null;
  const format = choice('format');
  const vertical = format==='tiktok';
  $('safeOptions').hidden = !vertical;
  if (!post) return;
  const margins = marginsFor(format);
  $('guide').toggleAttribute('hidden',true);
  $('warning').hidden = true;
  if (vertical && !margins) {
    $('save').disabled = true;
    $('warning').textContent = tr('range');
    $('warning').hidden = false;
    return;
  }
  const count = $('count').value.trim() || post.count;
  $('count').placeholder = post.count || tr('unknown');
  const sub = subscribers(count);
  const date = post.timestamp ? new Date(post.timestamp) : null;
  const p = {...post, views:$('views').checked ? post.views : '',
    date:date?.toLocaleDateString(lang,{day:'numeric',month:'long'}),
    time:date?.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'})};
  const opts = {lang, sub, theme:choice('theme'), reactions:$('reactions').checked, detail:detail[variant]};
  try {
    const resources = {...assets, icons:{...assets.icons,...p.icons}};
    let overflow = false;
    if (vertical) {
      try {
        render(canvas,tiktok,p,{...opts,margins,variant},resources);
      } catch (error) {
        if (error.message !== 'overflow') throw error;
        overflow = true;
        $('warning').textContent = tr('overflow');
        $('warning').hidden = false;
      }
    }
    if (!vertical || overflow) render(canvas,layouts[variant],p,opts,resources);
    else {
      const {top,bottom,left,right} = margins;
      const rect = {x:left,y:top,width:1080-left-right,height:1920-top-bottom};
      for (const key in rect) $('bounds').setAttribute(key,rect[key]);
      $('guide').toggleAttribute('hidden',!$('simulate').checked);
    }
    canvas.setAttribute('aria-label',[p.name,p.username,sub,p.spans.map(s=>s[0]).join('')].join(' '));
    resize(reset);
    if (status==='large') message();
    $('save').disabled = overflow || sending;
  } catch (e) {
    $('save').disabled = true;
    message(e.message==='large'?'large':'error');
    console.error(e);
  }
}

function translate() {
  document.documentElement.lang = lang;
  document.querySelectorAll('[data-label]').forEach(el => el.textContent = tr(el.dataset.label));
  document.querySelectorAll('.langs button').forEach(el => el.setAttribute('aria-pressed',String(el.lang===lang)));
  $('viewport').setAttribute('aria-label',tr('viewport'));
  for (const id of ['load','larger','smaller','fit','fitWidth']) {
    $(id).title = tr(id);
    $(id).setAttribute('aria-label',tr(id));
  }
  if (draft !== null) {
    $('url').value = tr('draft');
    $('load').title = tr('refresh');
    $('load').setAttribute('aria-label',tr('refresh'));
  }
  message(status);
  update();
}

async function load(sample=false) {
  const link = $('url').value.trim();
  if (draft !== null && (!initData || !/^[a-f0-9]{64}$/.test(draft))) return message('auth');
  if (draft === null && !/^((https?:\/\/)?t\.me\/)(s\/)?[a-z][a-z0-9_]{2,31}\/[1-9]\d{0,9}\/?([?#].*)?$/i.test(link)) {
    message('invalid');
    $('url').focus();
    return;
  }
  if (!sample && compact.matches) $('url').blur();
  if (staticDemo && link!==sampleLink) return message('api');
  $('load').disabled = true;
  message('loading');
  try {
    const local = sample || staticDemo;
    const url = local ? './assets/sample.json' : endpoint + '?url=' + encodeURIComponent(link.split(/[?#]/)[0]);
    const response = draft === null ? await fetch(url) : await fetch(new URL('draft', new URL(endpoint,location.href)), {
      method:'POST', headers:{'X-Telegram-Init-Data':initData}, body:draft,
      cache:'no-store', redirect:'error', referrerPolicy:'no-referrer'
    });
    if (!response.headers.get('content-type')?.includes('application/json')) throw Error('api');
    const data = await response.json();
    if (!response.ok) {
      if (draft !== null && response.status===404) throw Error('expired');
      throw Error(data.error);
    }
    const [image,avatar] = await Promise.all([picture(data.image),picture(data.avatar)]);
    const icons = Object.fromEntries(await Promise.all(
      Object.entries(data.icons || {}).map(async ([name,src]) => [name,await picture(src)])
    ));
    const attachments = await Promise.all((data.attachments || []).map(async ({src,...item}) => {
      try { return {...item,image:await picture(src)}; }
      catch {
        if (item.type==='photo') throw Error('media');
        return item;
      }
    }));
    post = {...data,image,avatar,icons,attachments};
    $('count').value = '';
    message(local && staticDemo ? 'sample' : '');
    update();
  } catch(e) {
    if (draft !== null && ['expired','auth'].includes(e.message)) {
      post = null;
      canvas.width = 0;
      canvas.removeAttribute('aria-label');
      $('save').disabled = true;
    }
    message(Object.hasOwn(labels,e.message) ? e.message : 'network');
  } finally {
    $('load').disabled = false;
  }
}

// Keep one set of controls and one input listener across both layouts.
const sheet = $('sheet');
const compact = matchMedia('(max-width: 760px), (max-width: 960px) and (max-height: 520px)');
$('settings').onclick = () => {
  sheet.append($('preferences'));
  sheet.showModal();
  sheet.scrollTop = 0;
};
function closeSheet() {
  if (!sheet.open || sheet.classList.contains('closing')) return;
  sheet.classList.add('closing');
  const animation = sheet.getAnimations().find(a => a.animationName === 'sheet-out');
  if (animation) animation.finished.then(() => sheet.close(), () => sheet.close());
  else sheet.close();
}
$('done').onclick = closeSheet;
sheet.oncancel = event => { event.preventDefault(); closeSheet(); };
sheet.onclick = event => {
  if (event.target !== sheet) return;
  const r = sheet.getBoundingClientRect();
  if (event.clientY < r.top || event.clientX < r.left || event.clientX > r.right) closeSheet();
};
sheet.onclose = () => {
  sheet.classList.remove('closing');
  sheet.before($('preferences'));
};

const formats = document.querySelector('.formats');
formats.addEventListener('input', event => {
  if (formats.parentElement === document.querySelector('header')) update(true);
});
function arrangeControls() {
  if (compact.matches) {
    const target = document.documentElement.classList.contains('site') ? $('options') : document.querySelector('header');
    target.prepend(formats);
  }
  else {
    if (sheet.open) sheet.close();
    document.querySelector('.layouts').after(formats);
  }
}
compact.onchange = arrangeControls;
arrangeControls();

$('source').onsubmit = event => { event.preventDefault(); load(); };
$('url').oninput = () => { if (status!=='loading') message(); };
$('options').oninput = event => update(event.target.id!=='count');
document.querySelectorAll('.langs button').forEach(el => el.onclick = () => {lang=el.lang; translate();});
$('fit').onclick = () => resize(true);
$('fitWidth').onclick = () => resize(true,true);
$('smaller').onclick = () => { zoom=Math.max(.05,zoom/1.25); resize(); };
$('larger').onclick = () => { zoom=Math.min(2,zoom*1.25); resize(); };
new ResizeObserver(() => resize(true)).observe($('viewport'));
if (miniApp) {
  $('save').querySelector('span').dataset.label = 'send';
  $('save').querySelector('path').setAttribute('d','M3 3l18 9-18 9 3-9-3-9zm3 9h15');
}

async function sendToChat(blob) {
  if (!initData) return message('auth');
  if (blob.size > 4400000) return message(draft !== null ? 'privateLarge' : 'tooBig');
  if (staticDemo) return message('api');
  const response = await fetch(new URL('send', new URL(endpoint,location.href)), {
    method:'POST', headers:{'X-Telegram-Init-Data':initData}, body:blob,
    redirect:'error', signal:AbortSignal.timeout(30000)
  });
  if (response.status===403) return message('auth');
  if (response.status===413) return message(draft !== null ? 'privateLarge' : 'tooBig');
  message(response.ok && (await response.json()).ok ? 'sent' : 'delivery');
}

$('save').onclick = async () => {
  if (sending) return;
  const name = post.key.replace('/','-')+'-'+variant+(choice('format')==='tiktok'?'-tiktok':'')+'.png';
  if (miniApp) {
    sending = $('save').disabled = true;
    message('sending');
  }
  try {
    const blob = await new Promise(resolve => canvas.toBlob(resolve));
    if (!blob) return message('error');
    if (miniApp) return await sendToChat(blob);
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = name;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href),30000);
  } catch {
    message(miniApp ? 'delivery' : 'error');
  } finally {
    if (miniApp) {
      sending = false;
      update(false);
    }
  }
};
const fromHash = location.hash.slice(1);
if (draft !== null) {
  $('url').readOnly = true;
  $('url').previousElementSibling.style.display = 'none';
  document.querySelector('label[for=url]').dataset.label = 'draft';
  $('load').querySelector('path').setAttribute('d','M20 6v5h-5M20 11a8 8 0 1 0-2 7');
}
if (Object.hasOwn(layouts,fromHash)) $(fromHash).checked = true;
translate();
$('load').disabled = true;
try {
  assets = await resources();
  const key = new URLSearchParams(location.search).get('post');
  if (draft !== null) {
    await load();
  } else if (key && /^[a-z][a-z0-9_]{2,31}\/[1-9][0-9]{0,9}$/i.test(key)) {
    $('url').value = 'https://t.me/' + key;
    await load();
  } else {
    await load(true);
  }
} catch (error) {
  message('media');
  console.error(error);
}

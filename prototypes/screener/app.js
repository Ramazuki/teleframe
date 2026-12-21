import { layout as A } from './A/layout.js';
import { layout as B } from './B/layout.js';
import { picture, render, resources } from './render.js';

const layouts = {A,B};
const detail = { A:true, B:false };
const $ = id => document.getElementById(id);
const choice = name => document.querySelector('input[name="'+name+'"]:checked').value;
const canvas = document.querySelector('canvas');
const labels = {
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
  unsupported:['Поддерживаются текст и одно фото.','Only text and single photos are supported.'],
  large:['Пост слишком большой для экспорта.','This post is too large to export.'],
  media:['Не удалось получить изображение.','Could not load the image.'],
  loading:['Загружаю пост…','Loading post…'], sample:['Сохранённый пример','Saved sample'],
  unknown:['Не указано','Unknown'], error:['Не удалось создать PNG.','Could not create PNG.']
};
let lang = 'ru', variant = 'A', post, assets, zoom, status = '';
const tr = key => labels[key][Number(lang==='en')];
const sampleLink = $('url').value;
const endpoint = document.querySelector('meta[name=post-api]')?.content || './api/post';
const staticDemo = endpoint === 'demo' || location.hostname.endsWith('.github.io') && endpoint === './api/post';

function message(key='') {
  status = key;
  $('status').textContent = key ? tr(key) : '';
  $('status').classList.toggle('error', !!key && !['loading','sample'].includes(key));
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
  $('override').hidden = !$('subscribers').checked;
  if (!post) return;
  const count = $('count').value.trim() || post.count;
  $('count').placeholder = post.count || tr('unknown');
  const sub = subscribers(count);
  const date = post.timestamp ? new Date(post.timestamp) : null;
  const p = {...post, views:$('views').checked ? post.views : '',
    date:date?.toLocaleDateString(lang,{day:'numeric',month:'long'}),
    time:date?.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'})};
  const opts = {lang, sub, theme:choice('theme'), reactions:$('reactions').checked, detail:detail[variant]};
  try {
    render(canvas,layouts[variant],p,opts,{...assets,icons:{...assets.icons,...p.icons}});
    canvas.setAttribute('aria-label',[p.name,p.username,sub,p.spans.map(s=>s[0]).join('')].join(' '));
    resize(reset);
    if (status==='large') message();
    $('save').disabled = false;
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
  message(status);
  update();
}

async function load(sample=false) {
  const link = $('url').value.trim();
  if (!/^((https?:\/\/)?t\.me\/)(s\/)?[a-z][a-z0-9_]{2,31}\/[1-9]\d{0,9}\/?([?#].*)?$/i.test(link)) {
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
    const response = await fetch(url);
    if (!response.headers.get('content-type')?.includes('application/json')) throw Error('api');
    const data = await response.json();
    if (!response.ok) throw Error(data.error);
    const [image,avatar] = await Promise.all([picture(data.image),picture(data.avatar)]);
    const icons = Object.fromEntries(await Promise.all(
      Object.entries(data.icons || {}).map(async ([name,src]) => [name,await picture(src)])
    ));
    post = {...data,image,avatar,icons};
    $('count').value = '';
    message(local && staticDemo ? 'sample' : '');
    update();
  } catch(e) {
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
$('done').onclick = () => sheet.close();
sheet.onclose = () => sheet.before($('preferences'));
compact.onchange = event => {
  if (!event.matches && sheet.open) sheet.close();
};

$('source').onsubmit = event => { event.preventDefault(); load(); };
$('url').oninput = () => { if (status!=='loading') message(); };
$('options').oninput = event => update(event.target.id!=='count');
document.querySelectorAll('.langs button').forEach(el => el.onclick = () => {lang=el.lang; translate();});
$('fit').onclick = () => resize(true);
$('fitWidth').onclick = () => resize(true,true);
$('smaller').onclick = () => { zoom=Math.max(.05,zoom/1.25); resize(); };
$('larger').onclick = () => { zoom=Math.min(2,zoom*1.25); resize(); };
new ResizeObserver(() => resize(true)).observe($('viewport'));
$('save').onclick = () => {
  const name = post.key.replace('/','-')+'-'+variant+'.png';
  canvas.toBlob(blob => {
    if (!blob) return message('error');
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = name;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href),30000);
  });
};
const fromHash = location.hash.slice(1);
if (Object.hasOwn(layouts,fromHash)) $(fromHash).checked = true;
translate();
$('load').disabled = true;
try {
  assets = await resources();
  await load(true);
} catch (error) {
  message('media');
  console.error(error);
}

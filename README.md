# TG Screener

[Открыть редактор на GitHub Pages](https://ramazuki.github.io/tg-screener/)

Редактор скриншотов публичных постов Telegram. Выберите [«Чат» или «Карточку»](prototypes/screener/comparison.md), затем цветовую тему. Для обоих вариантов можно скрыть просмотры, реакции и подписчиков или заменить число подписчиков своей строкой.

## Локальный запуск

Из корня репозитория с Python 3.10+ выполните

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r prototypes/requirements.txt
.venv/bin/python prototypes/server.py
```

Откройте [редактор](http://127.0.0.1:8765/). При старте используется сохранённый [пост Павла Дурова №584](https://t.me/durov/584). Введите ссылку вида `https://t.me/channel/123` и нажмите Enter или стрелку для загрузки из Telegram. Кнопка с процентом возвращает масштаб по размеру окна. PNG всегда имеет ширину 1080 пикселей.

На телефоне переключатель «Чат» и «Карточка» находится под превью. В «Настройках» можно выбрать тему и изменить подписи. Кнопка со стрелками разворачивает пост по ширине, а кнопка с процентом возвращает пост целиком. Масштаб предпросмотра не влияет на PNG.

Python запрашивает HTML публичного виджета и страницы канала, передаёт браузеру данные и изображения. Токен бота и авторизация в Telegram не нужны. Разметка виджета может измениться. Отсутствующее число подписчиков можно вписать самостоятельно. Дата и время зависят от часового пояса браузера.

## GitHub Pages

Исходный код находится в ветке `main`. [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) публикует корень ветки `gh-pages`. Сайт не запускает Python. Публичный виджет Telegram можно встроить, но браузер не разрешает читать его HTML с другого домена для создания собственного PNG.

Опубликованный сайт загружает посты через Python-функцию на Vercel Hobby. Вызов `GET https://tg-screener-api.vercel.app/api/post?url=...` передаёт обработчику публичную ссылку без параметров запроса. Для чтения из браузера разрешён origin `https://ramazuki.github.io`. Функция использует только публичные страницы Telegram и его CDN. CORS ограничивает браузерные запросы и не заменяет авторизацию. Ответ ограничен 4,4 МБ. В случае исчерпания бесплатных лимитов загрузка новых постов может временно перестать работать. Сохранённый пример и экспорт остаются доступны.

Для обновления обработчика используйте в проекте Vercel `tg-screener-api` только файлы `app.py`, `pyproject.toml`, `prototypes/server.py` с сохранением путей. Приложение WSGI загружается из `app:application`. Локальный запуск `prototypes/server.py` не требует Vercel. При переносе сайта на другой домен обновите разрешённый origin в `app.py`.

 Редактор поддерживает текст или одно фото с подписью. Приватные посты и альбомы не поддерживаются.

Для сборки демо выполните `python3 prototypes/package_pages.py`. Для подключения обработчика добавьте параметр `--api https://tg-screener-api.vercel.app/api/post`. Архив `prototypes/previews/tg-screener-pages.zip` содержит только статические файлы. Для обновления сайта распакуйте архив в рабочую копию ветки `gh-pages`, проверьте изменения и отправьте коммит в эту ветку. Сохраняйте файл `.nojekyll`.

## Проверки

```sh
python3 -m unittest discover -s prototypes
# Дополнительно, при запущенном локальном сервере
.venv/bin/python -m pip install playwright
.venv/bin/python -m playwright install chromium webkit
.venv/bin/python prototypes/check_browser.py
.venv/bin/python prototypes/check_mobile.py
```

Мобильные тесты эмулируют касания в Chromium и WebKit, проверяют обе ориентации и сохраняют скриншоты. Флаг `--live` у `check_browser.py` добавляет сетевой запрос тестового поста. Файлы проверки сохраняются в `prototypes/previews/` и исключены из Git.

## Источники оформления

- Цвета пузырей, шапки и акцентов взяты из [Night](https://github.com/DrKLO/Telegram/blob/master/TMessagesProj/src/main/assets/night.attheme), [Dark Blue](https://github.com/DrKLO/Telegram/blob/master/TMessagesProj/src/main/assets/darkblue.attheme) и [Day](https://github.com/DrKLO/Telegram/blob/master/TMessagesProj/src/main/assets/day.attheme) клиента Telegram Android. Контраст метаданных и реакций адаптирован для PNG.
- Латиница и кириллица Roboto из [CSS виджета](https://telegram.org/css/font-roboto.css?1), [лицензия шрифта](prototypes/screener/assets/Roboto-LICENSE.txt).
- [Узор Telegram](https://telegram.org/img/tgme/pattern.svg), [реакция](https://telegram.org/img/emoji/40/F09F94A5.png), [звезда](https://telegram.org/img/emoji/40/E2AD90.png) и [стандартный эмодзи](https://telegram.org/img/emoji/40/F09F9AAC.png) из виджета. Остальные эмодзи зависят от системы. Для кастомных реакций используются статические миниатюры Telegram, до пяти на пост. Кастомные эмодзи в тексте заменяются доступным в виджете текстовым эквивалентом.

## Экспорт TikTok

Выберите формат TikTok в редакторе или в «Настройках» на телефоне. Оба оформления создают PNG 1080 × 1920. Начальные отступы сверху, снизу, слева и справа составляют 240, 320, 48 и 160 пикселей. Они рассчитаны на примерный интерфейс. Проверьте результат на телефоне с фактическим описанием публикации и при необходимости поправьте отступы. Браузер запоминает формат и отступы. Пунктир и элементы интерфейса видны только в предпросмотре.

Если текст не помещается при размере 32 пикселя, редактор показывает оригинал и блокирует экспорт TikTok. Можно изменить отступы или выбрать «Оригинал». Автоматического разбиения на слайды пока нет.

Проверка с запущенным локальным редактором и установленными браузерами Playwright — `.venv/bin/python prototypes/check_tiktok.py`.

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

Откройте [редактор](http://127.0.0.1:8765/). При старте используется сохранённый [пост №22](https://t.me/ramazukitg/22). Введите ссылку вида `https://t.me/channel/123` и нажмите Enter или стрелку для загрузки из Telegram. Кнопка с процентом возвращает масштаб по размеру окна. PNG всегда имеет ширину 1080 пикселей.

На телефоне переключатель «Чат» и «Карточка» находится под превью. В «Настройках» можно выбрать тему и изменить подписи. Кнопка со стрелками разворачивает пост по ширине, а кнопка с процентом возвращает пост целиком. Масштаб предпросмотра не влияет на PNG.

Python запрашивает HTML публичного виджета и страницы канала, передаёт браузеру данные и изображения. Токен бота и авторизация в Telegram не нужны. Разметка виджета может измениться. Отсутствующее число подписчиков можно вписать самостоятельно. Дата и время зависят от часового пояса браузера.

## GitHub Pages

Исходный код находится в ветке `main`. [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) публикует корень ветки `gh-pages`. Сайт не запускает Python. Публичный виджет Telegram можно встроить, но браузер не разрешает читать его HTML с другого домена для создания собственного PNG.

По умолчанию статическая сборка открывает сохранённый пост №22. Чтобы принимать другие ссылки, нужен HTTPS-обработчик `GET /api/post?url=...`, который возвращает JSON в формате `prototypes.server.load` и разрешает запросы с сайта. Редактор поддерживает текст или одно фото с подписью. Приватные посты и альбомы не поддерживаются.

Для сборки демо выполните `python3 prototypes/package_pages.py`. Для подключения обработчика добавьте параметр `--api https://your-host.example/api/post`. Архив `prototypes/previews/tg-screener-pages.zip` содержит только статические файлы. Для обновления сайта распакуйте архив в рабочую копию ветки `gh-pages`, проверьте изменения и отправьте коммит в эту ветку. Сохраняйте файл `.nojekyll`.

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
- [Узор Telegram](https://telegram.org/img/tgme/pattern.svg), [реакция](https://telegram.org/img/emoji/40/F09F94A5.png) и [стандартный эмодзи](https://telegram.org/img/emoji/40/F09F9AAC.png) из виджета. Остальные эмодзи зависят от системы. Кастомные эмодзи заменяются доступным в виджете текстовым эквивалентом.

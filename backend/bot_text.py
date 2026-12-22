"""Telegram replies and profile text. English is the fallback locale."""
RU = {
    "description": "🖼 Превращай сообщения из Telegram в красивые картинки для соцсетей.\n\n💬 Отправь текст, перешли сообщение или вставь ссылку на публичный пост.\n\n🎨 Выбери оформление, настрой тему и детали.\n\n📥 Нажми «В чат» и получи готовый PNG без потери качества.",
    "short_description": "Оформляй сообщения и посты Telegram в PNG для соцсетей. Есть вертикальный формат для TikTok.",
    "commands": {"help":"Как сделать и сохранить скриншот", "start":"Начать с примера"},
    "start": (
        "Teleframe превращает сообщения Telegram в картинки.\n\n"
        "Пришли текст, перешли сообщение или отправь ссылку на публичный пост. "
        "Я пришлю кнопку «Открыть редактор». Выбери оформление и нажми «В чат», чтобы получить PNG.\n\n"
        "Можно начать с примера ниже. Подробная инструкция — /help."
    ),
    "help": (
        "Справка Teleframe\n\n"
        "1. Пришли сюда сообщение или ссылку на пост, например https://t.me/durov/584. "
        "Из закрытого канала перешли сам пост, если пересылка разрешена.\n\n"
        "2. Нажми «Открыть редактор». Выбери «Чат» или «Карточку». В настройках можно сменить тему. "
        "Для вертикальной картинки выбери TikTok 9:16.\n\n"
        "3. Нажми «В чат». Я пришлю PNG файлом без сжатия. Для публичного поста можно также выбрать «Открыть в браузере» → «Скачать PNG».\n\n"
        "Каждое сообщение оформляется отдельно. Альбом считается одним постом. Если пришли не все фото, обнови черновик кнопкой ↻.\n\n"
        "Личные сообщения и пересылки из закрытых каналов доступны только тебе в Telegram. Черновик удалится через час.\n\n"
        "English guide — /help en"
    ),
    "example":"Попробовать на примере", "editor":"Открыть редактор", "browser":"Открыть в браузере",
    "protected":"Это сообщение защищено от пересылки.",
    "private_link":"Перешли сам пост из закрытого канала, если пересылка разрешена. Приватная ссылка не даёт доступа к нему.",
    "unavailable":"Хранилище черновиков временно недоступно. Попробуй позже.",
    "unsupported":"Пришли текст, фото, видео, файл или стикер. Инструкция — /help.",
    "draft":"Черновик доступен только тебе в Telegram в течение часа. Оформи сообщение и нажми «В чат», чтобы получить PNG.",
    "album":"Альбом", "post":"Пост №{number}",
    "export":"Выбери оформление и нажми «В чат», чтобы получить PNG здесь.",
    "unknown":"Не знаю такой команды. Инструкция — /help.",
}

EN = {
    "description": "🖼 Turn Telegram messages into beautiful images for social media.\n\n💬 Send text, forward a message or paste a public post link.\n\n🎨 Choose a layout, customize the theme and adjust the details.\n\n📥 Tap “Send to chat” to get your full-quality PNG.",
    "short_description": "Turn Telegram posts and messages into shareable PNGs, including vertical images for TikTok.",
    "commands": {"help":"How to make and save a screenshot", "start":"Start with an example"},
    "start": (
        "Teleframe turns Telegram messages into images.\n\n"
        "Send text, forward a message or paste a public post link. "
        "Tap “Open editor”, choose a layout and tap “Send to chat” to get your PNG.\n\n"
        "Try the example below or use /help for a step-by-step guide."
    ),
    "help": (
        "How to use Teleframe\n\n"
        "1. Send a message or a public post link, such as https://t.me/durov/584. "
        "For a private channel, forward the post itself if forwarding is allowed.\n\n"
        "2. Tap “Open editor”. Choose “Chat” or “Card”. You can change the theme in Settings. "
        "For a vertical image, choose TikTok 9:16.\n\n"
        "3. Tap “Send to chat”. I’ll send the full-quality PNG as a file. For public posts you can also choose “Open in browser” → “Download PNG”.\n\n"
        "Each message gets its own image. An album counts as one post. If some photos are missing, tap ↻ to refresh the draft.\n\n"
        "Only you can open private drafts in Telegram. They expire after one hour.\n\n"
        "Russian guide — /help ru"
    ),
    "example":"Try an example", "editor":"Open editor", "browser":"Open in browser",
    "protected":"This message is protected against forwarding.",
    "private_link":"Please forward the post itself if forwarding is allowed. A private link does not grant access to the channel.",
    "unavailable":"Drafts are temporarily unavailable. Please try again later.",
    "unsupported":"Send text, a photo, a video, a file or a sticker. See /help for instructions.",
    "draft":"Only you can open this draft in Telegram. It expires in one hour. Choose a layout and tap “Send to chat” to receive your PNG.",
    "album":"Album", "post":"Post #{number}",
    "export":"Choose a layout and tap “Send to chat” to get your PNG here.",
    "unknown":"Unknown command. Use /help for instructions.",
}
TEXT = {"ru": RU, "en": EN}

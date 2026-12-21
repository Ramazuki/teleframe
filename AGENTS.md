# TG Screener

- Support Chat (A) and Card (B) with independent layout and color controls.
- Run `python3 prototypes/server.py` and check both PNG downloads with the sample post before changing the renderer.
- Run `python3 -m unittest discover -s prototypes` after changing Telegram parsing. Keep tests offline.
- Keep the static editor under `prototypes/screener/` with relative asset paths for GitHub Pages. Keep secrets and Telegram sessions out of the browser and Git.
- Preserve the full caption and @username even when subscribers or reactions are hidden.

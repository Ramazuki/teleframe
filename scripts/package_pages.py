"""Bundle only the static editor, with an optional external HTTPS post endpoint."""
import argparse
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parents[1] / "web"
parser = argparse.ArgumentParser()
parser.add_argument("--api", help="Public HTTPS endpoint ending in /api/post")
api = parser.parse_args().api
if api:
    target = urlsplit(api)
    if target.scheme != "https" or not target.hostname or target.username or target.query or target.fragment:
        parser.error("Use an HTTPS endpoint without credentials, query or fragment.")
bundle = root.parent / "previews" / "tg-screener-pages.zip"
bundle.parent.mkdir(exist_ok=True)
with ZipFile(bundle, "w", ZIP_DEFLATED) as archive:
    for source in sorted(root.rglob("*")):
        path = source.relative_to(root)
        if path.name == "index.html":
            html = source.read_text().replace('content="./api/post"', 'content="' + escape(api or "demo") + '"')
            archive.writestr(str(path), html)
        elif source.is_file() and (path.parts[0] == "assets" or path.suffix in {".js", ".css"}):
            archive.write(source, str(path))
print(bundle)

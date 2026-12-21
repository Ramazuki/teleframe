"""Check the downloadable site without touching the developer's output files."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile


class PagesBundle(unittest.TestCase):
    def test_static_site(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = Path(__file__).resolve().parents[1]
            shutil.copytree(source / "web", root / "web")
            (root / "scripts").mkdir()
            shutil.copy(source / "scripts/package_pages.py", root / "scripts")
            for args, endpoint in [([], "demo"), (["--api", "https://example.org/api/post"], "https://example.org/api/post")]:
                output = subprocess.check_output(
                    [sys.executable, root / "scripts/package_pages.py", *args], text=True, cwd=root
                )
                with ZipFile(output.strip()) as archive:
                    self.assertIn(f'content="{endpoint}"', archive.read("index.html").decode())
                    for name in ("app.js", "render.js", "tiktok.js", "A/layout.js", "B/layout.js", "assets/sample.json",
                                 "glacier.css", "assets/glacier.svg"):
                        self.assertIn(name, archive.namelist())
                    self.assertFalse(any(name.endswith((".py", ".md", "brief.json", "decision.json"))
                                         for name in archive.namelist()))

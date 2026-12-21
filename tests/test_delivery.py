import hmac
import io
import json
import os
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode

from app import application
from backend.telegram import parse_post

PNG = Path("web/assets/fire.png").read_bytes()


def signed(age=0):
    fields = dict(auth_date=int(time.time()) - age, user='{"id":123}', signature="example")
    secret = hmac.digest(b"WebAppData", b"test", "sha256")
    check = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    return urlencode(dict(fields, hash=hmac.digest(secret, check.encode(), "sha256").hex()))


@patch.dict(os.environ, TELEGRAM_BOT_TOKEN="test")
class Delivery(unittest.TestCase):
    def request(self, auth, data=PNG, **extra):
        env = {"PATH_INFO": "/api/send", "REQUEST_METHOD": "POST",
               "HTTP_ORIGIN": "https://ramazuki.github.io", "HTTP_X_TELEGRAM_INIT_DATA": auth,
               "CONTENT_TYPE": "image/png", "CONTENT_LENGTH": str(len(data)),
               "wsgi.input": io.BytesIO(data), **extra}
        def start(status, headers):
            self.status = int(status[:3])
            self.headers = dict(headers)
        application(env, start)
        return self.status

    def test_preflight(self):
        self.assertEqual(self.request("", REQUEST_METHOD="OPTIONS"), 200)
        self.assertIn("X-Telegram-Init-Data", self.headers["Access-Control-Allow-Headers"])

    @patch("urllib.request.urlopen")
    def test_only_signed_recipient(self, send):
        send.return_value.__enter__.return_value.read.return_value = b'{"ok":true}'
        self.assertEqual(self.request(signed(), QUERY_STRING="chat_id=555"), 200)
        req = send.call_args.args[0]
        self.assertTrue(req.full_url.endswith("/sendDocument"))
        self.assertIn(b'name="chat_id"\r\n\r\n123\r\n', req.data)
        self.assertIn(PNG, req.data)

    @patch("urllib.request.urlopen", side_effect=TimeoutError)
    def test_rejections(self, send):
        for auth in ["", signed(4000), signed().replace("123%7D","456%7D"), signed()+"&user=1"]:
            self.assertEqual(self.request(auth), 403)
        self.assertEqual(self.request(signed(), HTTP_ORIGIN="https://other.invalid"), 403)
        self.assertEqual(self.request(signed(), b"fake"), 400)
        self.assertEqual(self.request(signed(), CONTENT_LENGTH="4500001"), 413)
        send.assert_not_called()
        self.assertEqual(self.request(signed()), 502)


class Quotes(unittest.TestCase):
    def test_distinct_blocks(self):
        html = """<div class="tgme_widget_message" data-post="News/12"><div class="js-message_text">Before<blockquote><b>Hello</b><br><i>world</i><tg-emoji emoji-id="12">🔥</tg-emoji></blockquote><blockquote expandable>Next</blockquote>After</div></div>"""
        runs = parse_post(html, "News/12")["spans"]
        self.assertEqual(runs, [["Before",False,False], ["Hello",True,False,None,1],
                                ["\n",False,False,None,1], ["world",False,True,None,1],
                                ["🔥",False,False,"custom:12",1], ["Next",False,False,None,2],
                                ["After",False,False]])

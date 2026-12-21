import io
import json
import unittest
from unittest.mock import patch

from app import application


@patch.dict("os.environ", {"WEBHOOK_SECRET": "test-key"})
class BotTest(unittest.TestCase):
    def send(self, secret="test-key", chat="private", **fields):
        body = json.dumps({"message": {"chat": {"type": chat, "id": 42}, "message_id": 1, "date": 1700000000, **fields}}).encode()
        env = {"REQUEST_METHOD": "POST", "PATH_INFO": "/api/telegram",
               "CONTENT_LENGTH": str(len(body)), "wsgi.input": io.BytesIO(body),
               "HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN": secret}
        status = []
        result = json.loads(b"".join(application(env, lambda s, h: status.append(s))))
        self.assertEqual(status[0][:3], "200" if secret == "test-key" else "403")
        return result

    def test_post(self):
        origin = {"type":"channel","chat":{"username":"ramazukitg"},"message_id":22}
        result = self.send(forward_origin=origin, caption="text")
        self.assertEqual(result, self.send(text="https://t.me/s/ramazukitg/22?single"))
        self.assertEqual(result["method"], "sendMessage")
        self.assertEqual(result["chat_id"], 42)
        url = result["reply_markup"]["inline_keyboard"][0][0]["web_app"]["url"]
        self.assertEqual(url,"https://ramazuki.github.io/tg-screener/?post=ramazukitg/22")

    @patch.dict("os.environ", DRAFT_KEY="")
    def test_limits(self):
        self.send(secret="bad")
        self.assertEqual(self.send(chat="group", text="/start"), {})
        self.assertNotIn("reply_markup", self.send(forward_origin={"type":"hidden_user"},text="t.me/foo/1"))
        self.assertIn("reply_markup", self.send(text="/start"))
        self.assertNotIn("reply_markup", self.send(text="https://example.org"))

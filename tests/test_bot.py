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
        self.assertEqual(url,"https://ramazuki.github.io/tg-screener/?lang=en&post=ramazukitg/22")

    @patch.dict("os.environ", DRAFT_KEY="")
    def test_limits(self):
        self.send(secret="bad")
        self.assertEqual(self.send(chat="group", text="/start"), {})
        self.assertNotIn("reply_markup", self.send(forward_origin={"type":"hidden_user"},text="t.me/foo/1"))
        self.assertIn("reply_markup", self.send(text="/start"))
        self.assertNotIn("reply_markup", self.send(text="https://example.org"))

    def test_onboarding(self):
        for code, button, save in [('ru-RU','Попробовать на примере','В чат'),
                                   ('en','Try an example','Send to chat'),
                                   ('fr','Try an example','Send to chat')]:
            sender = {'language_code':code}
            start = self.send(text='/start campaign', **{'from':sender})
            help_reply = self.send(text='/help@teleframeapp', **{'from':sender})
            self.assertIn('/help',start['text'])
            self.assertIn(save,help_reply['text'])
            self.assertIn('TikTok',help_reply['text'])
            self.assertNotEqual(start['text'],help_reply['text'])
            self.assertEqual(start['reply_markup']['inline_keyboard'][0][0]['text'],button)

    @patch('backend.bot.store',return_value='a'*64)
    def test_english_workflow(self, store):
        def send(text, **fields):
            return self.send(text=text, **{'from':{'language_code':'en-US'}}, **fields)
        for text in ('t.me/durov/584', 'Hello', '/help', '/start'):
            result = send(text)
            button = result['reply_markup']['inline_keyboard'][0][0]
            self.assertIn('lang=en',button['web_app']['url'])
            self.assertNotRegex(str(result),'[А-Яа-я]')
        self.assertIn('forward',send('https://t.me/c/12/123')['text'].lower())
        self.assertIn('draft',send('/help',forward_origin={'type':'hidden_user'})['text'].lower())
        self.assertIn('Справка',send('/help ru')['text'])
        self.assertIn('/help',send('/unknown',entities=[{'type':'bot_command','offset':0}])['text'])

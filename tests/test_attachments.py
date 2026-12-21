from collections import OrderedDict
import unittest
from unittest.mock import patch
from backend.telegram import parse_post, load
from backend.bot import editor_reply

def widget(content):
    return '<div class="tgme_widget_message" data-post="News/12">'+content+'</div>'

photo = """<a class="tgme_widget_message_photo_wrap" style="background-image:url('https://cdn1.telesco.pe/file/a')"></a>"""
video = """<a class="tgme_widget_message_video_player"><i class="tgme_widget_message_video_thumb" style="background-image:url('https://cdn1.telesco.pe/file/v')"></i><video src="ignored"></video><time class="message_video_duration">0:13</time></a>"""
doc = """<a class="tgme_widget_message_document_wrap"><div class="tgme_widget_message_document_title">file.mp4</div><div class="tgme_widget_message_document_extra">26.2 MB</div></a>"""

class Attachments(unittest.TestCase):
    def test_album(self):
        html = widget(photo+video+photo+'<div class="js-message_text">One</div><div class="js-message_text">Two</div>')
        with patch("backend.telegram.download",side_effect=lambda url,photo=False: url[-1] if photo else html):
            p = load('t.me/News/12')
        self.assertEqual([x['src'] for x in p['attachments']],['a','v','a'])
        self.assertEqual(p['attachments'][1]['duration'],'0:13')
        self.assertEqual(''.join(x[0] for x in p['spans']),'One\nTwo')

    def test_file_sticker_video(self):
        html = widget(doc+'<div class="tgme_widget_message_sticker_wrap"><img src="sticker"></div><video></video>')
        files = parse_post(html,'News/12')['attachments']
        self.assertEqual([x['type'] for x in files],['document','sticker','video'])
        self.assertEqual(files[0]['name'],'file.mp4')
        self.assertEqual(files[1]['src'],'sticker')
        self.assertFalse(files[2]['src'])

    @patch.dict("os.environ", {"UPSTASH_REDIS_REST_URL":"", "KV_REST_API_URL":""})
    @patch("backend.albums._seen", new_callable=OrderedDict)
    def test_forward_once(self, seen):
        msg = dict(chat=dict(id=14,type='private'),media_group_id='999',
                   forward_origin=dict(type='channel',chat=dict(username='News'),message_id=12))
        self.assertIn('reply_markup', editor_reply(msg))
        msg['forward_origin']['message_id']=11
        self.assertEqual(editor_reply(msg),{})
        msg['chat']['id']=15
        self.assertIn('reply_markup', editor_reply(msg))

    def test_video_fallback(self):
        def fetch(url,photo=False):
            if photo:
                raise ValueError("media")
            return widget(video)
        with patch("backend.telegram.download",side_effect=fetch):
            self.assertIsNone(load('t.me/News/12')['attachments'][0]['src'])

    @patch.dict("os.environ", {"UPSTASH_REDIS_REST_URL":"https://example.invalid",
                               "UPSTASH_REDIS_REST_TOKEN":"test"})
    @patch("backend.albums.build_opener")
    def test_shared_claim(self, opener):
        from backend.albums import claim
        import json
        client=opener.return_value.open
        client.return_value.__enter__.return_value.read.side_effect = [
            b'{"result":"OK"}', b'{"result":null}']
        self.assertTrue(claim(1,'same'))
        self.assertFalse(claim(1,'same'))
        first, second = [json.loads(c.args[0].data) for c in client.call_args_list]
        self.assertEqual(first,second)
        self.assertEqual(first[0],"SET")
        self.assertEqual(first[3:5],["NX","EX"])

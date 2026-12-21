import time
import io
import json
import os
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from cryptography.fernet import Fernet

from app import application
from backend.bot import editor_reply
from tests.test_delivery import signed


class Drafts(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, TELEGRAM_BOT_TOKEN='test', DRAFT_KEY=Fernet.generate_key().decode())
        env.start()
        self.addCleanup(env.stop)
        self.records = {}

        def redis(*cmd):
            if cmd[0] == 'HVALS':
                return list(self.records.get(cmd[1], {}).values())
            _, _, _, key, field, encrypted, ttl = cmd
            self.assertEqual(ttl, 3600)
            first = key not in self.records
            self.records.setdefault(key, {}).setdefault(field, encrypted)
            return int(first)

        store = patch('backend.drafts.command', side_effect=redis)
        store.start()
        self.addCleanup(store.stop)

    def send(self, **kw):
        return editor_reply({'chat':{'id':123,'type':'private'},'from':{'id':123,'first_name':'Me'},
                             'message_id':7, 'date':1700000000, **kw})

    def draft(self, reply):
        rows = reply['reply_markup']['inline_keyboard']
        self.assertEqual(len(rows),1)
        return parse_qs(urlsplit(rows[0][0]['web_app']['url']).query)['draft'][0]

    def read(self, draft, status=200, auth=None):
        data = draft.encode()
        env = {'REQUEST_METHOD':'POST','PATH_INFO':'/api/draft','HTTP_ORIGIN':'https://ramazuki.github.io',
               'HTTP_X_TELEGRAM_INIT_DATA':auth or signed(), 'CONTENT_LENGTH':str(len(data)),
               'wsgi.input':io.BytesIO(data)}
        result = application(env, lambda s,h:self.assertEqual(int(s[:3]),status))
        return json.loads(result[0])

    def test_owner_and_formatting(self):
        msg = self.send(text='😀 Hello', entities=[dict(type='bold',offset=3,length=5),
                         dict(type='blockquote',offset=0,length=8)],
                         forward_origin=dict(type='user',sender_user=dict(first_name='Alice',username='alice')))
        key = self.draft(msg)
        self.assertNotIn('Alice', str(msg)+str(self.records))
        self.assertNotIn('Hello', str(msg)+str(self.records))
        post = self.read(key)
        self.assertEqual(post['username'],'@alice')
        self.assertEqual(post['name'],'Alice')
        self.assertEqual(post['spans'],[['😀 ',False,False,None,2],['Hello',True,False,None,2]])
        self.read(key,403,'invalid')
        self.read(key,403,signed(3700))
        with patch('backend.drafts.recipient',return_value=99):
            self.read(key,404)
        self.records.clear()
        self.read(key,404)

    def test_album(self):
        attrs = dict(media_group_id='abc',forward_origin=dict(type='channel',chat={'title':'Closed'},date=1600000000))
        reply = self.send(**attrs,message_id=9,video={'thumbnail':{'file_id':'thumb'},'duration':67})
        other = self.send(**attrs,caption='Secret',photo=[{'file_id':'one','width':640}])
        self.assertEqual(other,{})
        with patch('backend.drafts.picture',side_effect=lambda token,file_id: 'image:'+file_id):
            post = self.read(self.draft(reply))
        self.assertEqual([a['src'] for a in post['attachments']],['image:one','image:thumb'])
        self.assertEqual(post['name'],'Closed')
        self.assertEqual(post['username'],'')
        self.assertEqual(post['spans'][0][0],'Secret')
        self.assertEqual(post['attachments'][1]['duration'],'1:07')
        self.assertNotIn('file_id',str(post))

    def test_independent_and_hidden(self):
        a = self.send(text='Hello')
        b = self.send(message_id=8, text='https://t.me/durov/584',
                      forward_origin=dict(type='hidden_user',sender_user_name='Anon'))
        self.assertNotEqual(self.draft(a),self.draft(b))
        self.assertEqual(self.read(self.draft(a))['name'],'Me')
        self.assertEqual(self.read(self.draft(b))['name'],'Anon')
        self.assertNotIn('reply_markup',self.send(text='https://t.me/c/123/4'))
        self.assertNotIn('reply_markup',self.send(has_protected_content=True,text='blocked'))

    def test_expired_ciphertext_and_replay(self):
        message = dict(text='One', message_id=108)
        key = self.draft(self.send(**message))
        self.assertEqual(self.send(**message), {})
        record = next(iter(self.records.values()))
        field = next(iter(record))
        cipher = Fernet(os.environ["DRAFT_KEY"].encode())
        data = cipher.decrypt(record[field].encode())
        record[field] = cipher.encrypt_at_time(data, int(time.time()) - 3700).decode()
        self.read(key,404)
        record[next(iter(record))] = 'invalid'
        self.read(key,404)

    def test_attachments(self):
        doc = self.send(document={'file_name':'Invoice.pdf','file_size':2048,'file_id':'secret'})
        self.assertEqual(self.read(self.draft(doc))['attachments'],[{'type':'document','name':'Invoice.pdf','size':'2 KB'}])
        sticker = self.send(message_id=8, sticker={'file_id':'video','is_video':True,'thumbnail':{'file_id':'preview'}})
        with patch('backend.drafts.picture',side_effect=TimeoutError) as picture:
            self.assertEqual(self.read(self.draft(sticker))['attachments'],[{'type':'sticker'}])
            picture.assert_called_once_with('test','preview')
        missing = self.send(message_id=9,photo=[{'file_id':'bad','width':200}])
        with patch('backend.drafts.picture',side_effect=TimeoutError):
            self.assertEqual(self.read(self.draft(missing),400),{'error':'media'})


class Marketplace(unittest.TestCase):
    @patch.dict(os.environ, {"KV_REST_API_URL":"https://test.invalid","KV_REST_API_TOKEN":"test"}, clear=True)
    @patch("backend.drafts.build_opener")
    def test_vercel_credentials(self, opener):
        from backend.drafts import command
        opener.return_value.open.return_value.__enter__.return_value = io.BytesIO(b'{"result":[]}')
        self.assertEqual(command("HVALS", "test"), [])
        req = opener.return_value.open.call_args.args[0]
        self.assertEqual(req.full_url, "https://test.invalid")
        self.assertEqual(req.get_header("Authorization"), "Bearer test")

import unittest
from unittest.mock import patch

from backend.telegram import download, parse_post, post_key, subscribers

HTML = """
<div class="tgme_widget_message" data-post="News/12">
<a class="tgme_widget_message_owner_name">My channel</a>
<div class="js-message_text">One &amp; <b>two<i>!</i></b><br>Three</div>
<span class="tgme_reaction"><i class="emoji"><b>🔥</b></i>12</span>
<span class="tgme_widget_message_views">51</span>
</div>
"""


class PublicPost(unittest.TestCase):
    def test_links(self):
        for url in ["https://t.me/News/12?single", "t.me/s/News/12/", "https://t.me/News/12#abc"]:
            self.assertEqual(post_key(url), "News/12")
        for url in ["https://t.me.example.com/News/12", "t.me/c/123/12", "t.me/News/-1",
                    "https://localhost/t.me/News/12", "t.me/News/12/other"]:
            with self.assertRaises(ValueError):
                post_key(url)

    def test_cdn_restriction(self):
        for url in ["http://localhost", "https://cdn4.telesco.pe.example/file/x", "file:///etc/hosts"]:
            with self.assertRaisesRegex(ValueError, "media"):
                download(url, photo=True)

    def test_rich_text_and_reactions(self):
        post = parse_post(HTML, "news/12")
        self.assertEqual(post["username"], "@News")
        self.assertEqual(post["name"], "My channel")
        self.assertEqual(post["spans"], [["One & ",False,False],["two",True,False],
                                        ["!",True,True],["\n",False,False],["Three",False,False]])
        self.assertEqual(post["reactions"], [["🔥","12"]])
        self.assertEqual(post["views"], "51")
        self.assertIsNone(post["image"])

    def test_custom_reactions_and_stars(self):
        reactions = """
        <span class="tgme_reaction"><i class="icon-telegram-stars"></i>10</span>
        <span class="tgme_reaction"><tg-emoji emoji-id="123"></tg-emoji>5</span>
        <span class="tgme_reaction"><tg-emoji emoji-id="../"></tg-emoji>1</span>
        """
        post = parse_post(HTML.replace("</div>\n", reactions + "</div>\n", 1), "News/12")
        self.assertIn(["⭐","10"], post["reactions"])
        self.assertIn(["custom:123","5"], post["reactions"])
        self.assertEqual(len(post["reactions"]),3)

    def test_missing_and_album(self):
        with self.assertRaisesRegex(ValueError,"missing"):
            parse_post(HTML, "News/13")
        with self.assertRaisesRegex(ValueError,"unsupported"):
            parse_post(HTML.replace("js-message_text","tgme_widget_message_grouped_wrap"),"News/12")

    @patch("backend.telegram.download")
    def test_public_subscribers(self, fetch):
        for label, count in [("1 subscriber","1"), ("12 345 subscribers","12345"), ("public channel","")]:
            fetch.return_value = f'<div class="tgme_page_extra">{label}</div>'
            self.assertEqual(subscribers("News"),count)

    @patch("backend.telegram.download")
    def test_shared_emoji_and_fallback(self, fetch):
        from backend.telegram import load
        emoji = '<tg-emoji emoji-id="123"><i class="emoji">🚬</i></tg-emoji>'
        html = HTML.replace('Three', emoji * 2).replace('<i class="emoji"><b>🔥</b></i>', emoji)
        for available in (True, False):
            def get(url, photo=False):
                if photo:
                    return "thumbnail"
                if url.endswith(".json"):
                    if not available:
                        raise OSError()
                    return '{"thumb":"image"}'
                return html
            fetch.reset_mock()
            fetch.side_effect = get
            post = load("t.me/News/12")
            self.assertEqual(post["spans"][-2:], [["🚬", False, False, "custom:123"]] * 2)
            self.assertEqual(post["icons"], {"custom:123":"thumbnail"} if available else {})
            self.assertEqual(post["reactions"], [["custom:123" if available else "🚬", "12"]])
            self.assertEqual(sum(c.args[0].endswith("/123.json") for c in fetch.call_args_list), 1)

    def test_custom_emoji_request_limit(self):
        from concurrent.futures import ThreadPoolExecutor
        from backend.custom_emoji import schedule
        keys = ["custom:../", "custom:1"] + [f"custom:{i}" for i in range(1, 20)]
        with ThreadPoolExecutor(2) as pool:
            jobs = schedule(keys, pool, lambda url: "{}")
        self.assertEqual(list(jobs), [f"custom:{i}" for i in range(1, 11)])
        self.assertTrue(all(job.result() is None for job in jobs.values()))

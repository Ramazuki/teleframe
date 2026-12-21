import unittest
from unittest.mock import patch

from server import download, parse_post, post_key, subscribers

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

    @patch("server.download")
    def test_public_subscribers(self, fetch):
        for label, count in [("1 subscriber","1"), ("12 345 subscribers","12345"), ("public channel","")]:
            fetch.return_value = f'<div class="tgme_page_extra">{label}</div>'
            self.assertEqual(subscribers("News"),count)

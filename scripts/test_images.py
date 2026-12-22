import unittest
from types import SimpleNamespace
from unittest.mock import patch

import requests
from bs4 import BeautifulSoup

import images


class ThumbnailTests(unittest.TestCase):
    page = "https://www.forum18.org/archive.php?article_id=5"

    def test_rss(self):
        entry = SimpleNamespace(link=self.page, media_content=[
            {"url": "/pixel.jpg", "width": "1"}, {"url": "/photo.jpg"}])
        self.assertEqual(images.rss_image(entry), "https://www.forum18.org/photo.jpg")

    def test_article(self):
        soup = BeautifulSoup("""
            <meta property="og:image" content="/image.php?id=3&amp;format=large_web">
            <article><figure><img src="/other.jpg"></figure></article>
        """, "html.parser")
        self.assertEqual(images.article_image(self.page, soup),
                         "https://www.forum18.org/image.php?id=3&format=large_web")
        soup.meta["content"] = "/logo.png"
        self.assertEqual(images.article_image(self.page, soup), "https://www.forum18.org/other.jpg")

    def test_rejected(self):
        for src in ("javascript:void(0)", "//example.com/ad.jpg", "/pixel.gif",
                    "/ads/foo.png", "/ChinaAid.jpeg", "/track.jpg"):
            attrs = {"height": "1"} if src == "/track.jpg" else {}
            self.assertIsNone(images.candidate(self.page, src, attrs))

    def test_sitemap(self):
        xml = b"""<urlset xmlns="urn:s" xmlns:i="urn:i"><url>
        <loc>https://persecution.org/post/</loc>
        <i:image><i:loc>https://persecution.org/photo.png</i:loc></i:image>
        </url></urlset>"""
        self.assertEqual(images.sitemap_images(xml),
                         {"https://persecution.org/post/": "https://persecution.org/photo.png"})

    @patch("images.requests.get", side_effect=requests.Timeout)
    def test_timeout(self, get):
        self.assertIsNone(images.fetch_image(self.page))

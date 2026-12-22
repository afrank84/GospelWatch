import unittest
from types import SimpleNamespace
from unittest.mock import patch

import collect
from relevance import article_link, relevant


class ReviewTests(unittest.TestCase):
    def test_navigation_and_share(self):
        for path in ("latest-news/?share=x", "persecution-by-province/",
                     "uncensored-news/", "category/news/"):
            self.assertFalse(article_link("https://chinaaid.org/" + path, "Church raid"))
        self.assertTrue(article_link("https://chinaaid.org/persecution-by-province/case/", "Church raid"))

    def test_reviewed_exclusion(self):
        url = "https://chinaaid.org/news/chinaaid-opens-nominations-for-2026-lin-zhao-freedom-award/?utm_source=test"
        self.assertFalse(article_link(url, "Updated title"))

    def test_context(self):
        self.assertFalse(relevant("Flood damages church in Nepal"))
        self.assertFalse(relevant("Authorities arrest a fraud suspect"))
        self.assertFalse(relevant("Death of a pastor after illness"))
        self.assertTrue(relevant("Police disperse house church gathering"))
        self.assertTrue(relevant("Three detained in Beijing", "<p>Police targeted a pastor.</p>"))
        self.assertFalse(relevant("Authorities arrest a suspect", "x" * 610 + " Christian charity"))

    @patch("collect.feedparser.parse")
    def test_feed(self, parse):
        titles = ["Suspect arrested for theft", "Prayer event for jailed Christians",
                  "Church leaders detained in China"]
        parse.return_value = SimpleNamespace(entries=[
            SimpleNamespace(title=t, link=f"https://example.org/{i}", summary="")
            for i, t in enumerate(titles)])
        reports = []
        collect.process_feed({"name": "ICC"}, reports)
        self.assertEqual([r["title"] for r in reports], titles[2:])

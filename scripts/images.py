"""Resolve publisher-hosted thumbnails. Image failures never drop a report."""
import re
from functools import lru_cache
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

HOSTS = {"chinaaid.org", "persecution.org", "morningstarnews.org",
         "forum18.org", "opendoorsus.org"}
JUNK = re.compile(r"(?:^|[/_.-])(?:chinaaid\.jpeg|logo\w*|avatar|favicon|pixel|tracking|spacer|"
                  r"ads?|advert\w*|banner|donate|placeholder|1x1|persecution-101)(?:[/_.-]|$)", re.I)


def publisher(url):
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").removeprefix("www.")
        if (parts.scheme == "https" and host in HOSTS and not parts.username
                and parts.port in (None, 443) and "\\" not in url):
            return host
    except ValueError:
        pass
    return None


def candidate(page, src, attrs):
    if not src or not isinstance(src, str):
        return None
    try:
        url = urljoin(page, src.strip())
        path = urlsplit(url).path
    except ValueError:
        return None
    if not publisher(page) or publisher(url) != publisher(page) or JUNK.search(path):
        return None
    for axis in ("width", "height"):
        size = str(attrs.get(axis, "")).removesuffix("px")
        if size.isdigit() and int(size) < 100:
            return None
    if re.search(r"\.(?:jpe?g|png|webp|avif)$", path, re.I) or path == "/image.php":
        return url
    return None


def rss_image(entry):
    for field in ("media_content", "media_thumbnail", "enclosures"):
        for item in getattr(entry, field, []):
            image = candidate(entry.link, item.get("url") or item.get("href"), item)
            if image:
                return image
    return None


def article_image(page, soup):
    for selector in ('meta[property="og:image"]', 'meta[name="twitter:image"]',
                     'img.wp-post-image, .elementor-widget-theme-post-featured-image img',
                     'article figure img, .entry-content img, img[src*="article_thumbnail"]'):
        for tag in soup.select(selector):
            src = tag.get("content") or tag.get("data-src") or tag.get("src")
            image = candidate(page, src, tag)
            if image:
                return image
    return None


def sitemap_images(xml):
    images = {}
    for node in ElementTree.fromstring(xml):
        page = node.findtext("{*}loc", "").strip()
        for loc in node.findall("{*}image/{*}loc"):
            image = candidate(page, loc.text, {})
            if image:
                images[page] = image
                break
    return images


@lru_cache(maxsize=1)
def icc_images():
    try:
        response = requests.get("https://persecution.org/post-sitemap.xml", timeout=12)
        response.raise_for_status()
        return sitemap_images(response.content)
    except (requests.RequestException, ElementTree.ParseError):
        return {}


def fetch_image(page):
    host = publisher(page)
    if not host:
        return None
    try:
        response = requests.get(page, timeout=8, allow_redirects=False)
        if response.status_code == 200:
            image = article_image(page, BeautifulSoup(response.content, "html.parser"))
            if image:
                return image
    except requests.RequestException:
        pass
    if host == "persecution.org":
        return icc_images().get(page)
    return None

"""SEO checks for index.html, robots.txt and sitemap.xml (no network)."""

import json
import struct
import unittest
import xml.etree.ElementTree as ET
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE_URL = "https://backburner036-prog.github.io/taskmarket-visualizer/"
SITEMAP_NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


class HeadParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_head = False
        self.metas = []
        self.canonicals = []
        self.titles = []
        self.json_ld = []
        self._capture = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "head":
            self.in_head = True
        if not self.in_head:
            return
        if tag == "meta" and "content" in attrs:
            self.metas.append(
                (attrs.get("name") or attrs.get("property"), attrs["content"])
            )
        elif tag == "link" and attrs.get("rel") == "canonical":
            self.canonicals.append(attrs["href"])
        elif tag == "title":
            self.titles.append("")
            self._capture = self.titles
        elif tag == "script" and attrs.get("type") == "application/ld+json":
            self.json_ld.append("")
            self._capture = self.json_ld

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False
        self._capture = None

    def handle_data(self, data):
        if self._capture is not None:
            self._capture[-1] += data


class SeoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.head = HeadParser()
        cls.head.feed((ROOT / "index.html").read_text(encoding="utf-8"))
        cls.meta = dict(cls.head.metas)

    def test_required_tags_present_once(self):
        counts = Counter(name for name, _ in self.head.metas)
        required = (
            "description author robots "
            "og:title og:description og:type og:url og:site_name og:locale "
            "og:image og:image:type og:image:width og:image:height og:image:alt "
            "twitter:card twitter:title twitter:description "
            "twitter:image twitter:image:alt"
        ).split()
        for name in required:
            with self.subTest(name=name):
                self.assertEqual(counts[name], 1)
                self.assertTrue(self.meta[name].strip())
        self.assertEqual(len(self.head.titles), 1)

    def test_urls_agree(self):
        self.assertEqual(self.head.canonicals, [SITE_URL])
        self.assertEqual(self.meta["og:url"], SITE_URL)
        self.assertEqual(self.meta["og:image"], SITE_URL + "og.png")
        self.assertEqual(self.meta["twitter:image"], self.meta["og:image"])

    def test_page_is_indexable(self):
        self.assertNotIn("noindex", self.meta["robots"])

    def test_share_image_matches_declared_size(self):
        data = (ROOT / "og.png").read_bytes()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", data[16:24])
        self.assertEqual(str(width), self.meta["og:image:width"])
        self.assertEqual(str(height), self.meta["og:image:height"])

    def test_json_ld(self):
        self.assertEqual(len(self.head.json_ld), 1)
        data = json.loads(self.head.json_ld[0])
        self.assertEqual(data["@context"], "https://schema.org")
        self.assertEqual(data["url"], SITE_URL)
        self.assertIn("AKAS", data["creator"]["name"])

    def test_sitemap_and_robots(self):
        root = ET.parse(ROOT / "sitemap.xml").getroot()
        self.assertEqual(root.tag, SITEMAP_NS + "urlset")
        locs = [el.text for el in root.iter(SITEMAP_NS + "loc")]
        self.assertEqual(locs, [SITE_URL])
        robots = (ROOT / "robots.txt").read_text(encoding="utf-8").splitlines()
        self.assertIn(f"Sitemap: {SITE_URL}sitemap.xml", robots)
        self.assertNotIn("Disallow: /", robots)


if __name__ == "__main__":
    unittest.main()

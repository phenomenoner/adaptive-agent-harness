"""Offline tests for the publication tree, localized links and public evidence."""

import json
import re
import unittest
import xml.etree.ElementTree as ET
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urljoin, urlsplit

from website import build as site


class Page(HTMLParser):
    def __init__(self, html: str):
        super().__init__()
        self.tags = []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def find(self, element, **attributes):
        return [
            tag
            for name, tag in self.tags
            if name == element and all(tag.get(k) == v for k, v in attributes.items())
        ]


class WebsiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.output = Path(temp.name)
        site.build(cls.output)
        cls.urls = {lang: site.BASE + site.path_for(lang) for lang in site.LANGUAGES}
        cls.pages = {
            lang: (cls.output / site.path_for(lang) / "index.html").read_text(encoding="utf-8")
            for lang in site.LANGUAGES
        }

    def test_readmes_and_language_order(self):
        root = (site.ROOT / "README.md").read_text(encoding="utf-8")
        links = re.findall(r"\]\(docs/i18n/README\.([\w-]+)\.md\)", root)
        # The first links live in the quick-start navigation. Read the language row.
        row = next(line for line in root.splitlines() if "[English](README.md)" in line)
        expected = ["en", *re.findall(r"\]\(docs/i18n/README\.([\w-]+)\.md\)", row)]
        self.assertEqual(list(self.urls), expected)
        self.assertEqual(set(links), set(expected[1:]))
        for lang, url in self.urls.items():
            readme = (site.ROOT / site.readme_for(lang)).read_text(encoding="utf-8")
            self.assertIn(f"]({url})", readme)
            self.assertIn(f"{site.REPO}/blob/main/{site.readme_for(lang)}", self.pages[lang])

    def test_static_content_and_reciprocal_links(self):
        variants = {**self.urls, "x-default": site.BASE}
        titles = set()
        for lang, html in self.pages.items():
            with self.subTest(lang=lang):
                page = Page(html)
                self.assertEqual(page.find("html")[0]["lang"], lang)
                self.assertEqual(page.find("html")[0]["dir"], "rtl" if lang == "ar" else "ltr")
                self.assertEqual(len(page.find("h1")), 1)
                self.assertEqual(len(page.find("main")), 1)
                self.assertIn("<mark>refund=</mark>42", html)
                self.assertIn(site.COMMANDS, html)
                self.assertEqual(page.find("link", rel="canonical")[0]["href"], self.urls[lang])
                alternates = page.find("link", rel="alternate")
                self.assertEqual(len(alternates), len(variants))
                self.assertEqual({a["hreflang"]: a["href"] for a in alternates}, variants)
                languages = [a for a in page.find("a") if "hreflang" in a]
                self.assertEqual([a["hreflang"] for a in languages], list(self.urls))
                for item in languages:
                    self.assertEqual(
                        urljoin(self.urls[lang], item["href"]), self.urls[item["hreflang"]]
                    )
                meta = {m["property"]: m["content"] for m in page.find("meta") if "property" in m}
                self.assertEqual(meta["og:url"], self.urls[lang])
                self.assertTrue(meta["og:image:alt"])
                self.assertIn(meta["og:description"], unescape(html.split("<body>")[1]))
                titles.add(meta["og:title"])
        self.assertEqual(len(titles), len(self.urls))

    def test_machine_readable_sources(self):
        sitemap = ET.parse(self.output / "sitemap.xml")
        locations = sitemap.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")
        self.assertEqual([node.text for node in locations], list(self.urls.values()))
        overview = (self.output / "llms.txt").read_text(encoding="utf-8")
        for lang, html in self.pages.items():
            self.assertIn(f"({self.urls[lang]})", overview)
            data = html.split('<script type="application/ld+json">')[1].split("</script>")[0]
            _, page, app = json.loads(data)["@graph"]
            self.assertEqual(page["url"], self.urls[lang])
            self.assertEqual(page["inLanguage"], lang)
            self.assertEqual(page["mainEntity"]["@id"], app["@id"])
            self.assertEqual(app["codeRepository"], site.REPO)
            self.assertEqual(app["softwareVersion"], site.TAG[1:])
            self.assertIn(app["installUrl"], html.split("<body>")[1])
            self.assertIn(app["releaseNotes"], html.split("<body>")[1])

    def test_subpath_navigation_and_assets(self):
        for lang, html in self.pages.items():
            page = Page(html)
            ids = [attrs["id"] for _, attrs in page.tags if "id" in attrs]
            self.assertEqual(len(ids), len(set(ids)))
            for _, tag in page.tags:
                target = tag.get("href") or tag.get("src")
                if not target:
                    continue
                if target.startswith("#"):
                    self.assertIn(target[1:], ids)
                    continue
                url = urljoin(self.urls[lang], target)
                if url.startswith(site.BASE):
                    file = self.output / url.removeprefix(site.BASE)
                    self.assertTrue(file.exists(), (lang, url))
                else:
                    self.assertEqual(urlsplit(url).scheme, "https")
                    self.assertTrue(url.startswith(site.REPO), url)
        faces = self.output / "assets/fonts/faces.css"
        for font in re.findall(r"url\((.*?)\)", faces.read_text(encoding="utf-8")):
            self.assertTrue((faces.parent / font).read_bytes().startswith(b"wOF2"))

    def test_fresh_output_only(self):
        with self.assertRaises(ValueError):
            site.build(self.output)
        for item in self.output.rglob("*"):
            self.assertFalse(item.is_symlink())
            if item.is_file():
                self.assertIn(
                    item.suffix, {".html", ".css", ".js", ".jpg", ".svg", ".woff2", ".txt", ".xml"}
                )

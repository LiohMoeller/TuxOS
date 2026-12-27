#!/usr/bin/env python3
"""Check language coverage, static links and byte-identical image assets."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
from build import BASE, ISO, SUMS, VERSION, PROGRAMME_IMAGES, RESTORE_IMAGE, overview
import json
import re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "_site"
LOCALES = json.loads((ROOT / "website/locales.json").read_text())
def check_locales(locales):
    assert set(locales) == {"de", "en", "fr", "it", "es", "nl", "pt", "ja"}
    keys = set(locales["en"])
    for code, d in locales.items():
        assert set(d) == keys, (code, "missing or extra locale keys")
        assert all(isinstance(v, str) and v.strip() for k, v in d.items() if k != "programmes_apps"), code
        assert len(d["programmes_apps"]) == len(PROGRAMME_IMAGES)
        for app in d["programmes_apps"]:
            assert set(app) == {"title", "description", "alt"}
            assert all(isinstance(v, str) and v.strip() for v in app.values())
        # These are full sentences, not international product names.
        if code != "en":
            for key in ("hero_intro", "support_why", "programmes_intro", "patreon_description", "kde_connect_description"):
                assert d[key] != locales["en"][key], (code, key, "untranslated fallback")

class Document(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids, self.links, self.images, self.lightboxes = set(), [], [], []
        self.lang = None
        self.labels, self.canonicals, self.alternates = [], [], {}
        self.headings, self.screenshot_alts = [], []
        self.feed(path.read_text())

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a["lang"]
        if "id" in a:
            assert a["id"] not in self.ids
            self.ids.add(a["id"])
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.headings.append(int(tag[1]))
        for attr in ("aria-labelledby", "aria-describedby", "aria-controls"):
            if attr in a:
                self.labels.extend(a[attr].split())
        if tag == "link" and a.get("rel") == "canonical":
            self.canonicals.append(a["href"])
        if tag == "link" and a.get("rel") == "alternate" and "hreflang" in a:
            assert a["hreflang"] not in self.alternates
            self.alternates[a["hreflang"]] = a["href"]
        if "href" in a:
            self.links.append(a["href"])
            if a.get("aria-controls") == "image-viewer":
                assert a.get("aria-haspopup") == "dialog"
                assert tag == "a"
                self.lightboxes.append(a["href"])
        if "src" in a:
            self.links.append(a["src"])
            if tag == "img":
                self.images.append(a["src"])
                assert "alt" in a
                if "screenshots/" in a["src"]:
                    assert a["alt"].strip(), ("empty screenshot alt", a["src"])
                    self.screenshot_alts.append((a["src"], a["alt"]))

def check_page(locale, page):
    doc = Document(page)
    html = page.read_text()
    assert doc.lang == locale
    assert doc.headings.count(1) == 1 and doc.headings[0] == 1
    assert "status" not in doc.ids
    download = re.search(r'<section class="prose download" id="detail-0">(.*?)</section>', html, re.S)
    assert download, (locale, "download section missing")
    safety = re.search(r'<p id="install-warning"><strong>(.*?)</strong></p>\s*<div class="actions">', download[1], re.S)
    assert safety, (locale, "destructive-install warning missing before download actions")
    from html import unescape
    assert unescape(safety[1]) == overview(locale)["warning"]
    assert all(word not in safety[1] for word in ("VirtIO", "SATA", "NVMe"))
    assert all(label in doc.ids for label in doc.labels), (locale, "unresolved ARIA reference")
    assert doc.canonicals == [BASE + locale + "/"], (locale, "canonical")
    assert doc.alternates == {**{k: BASE + k + "/" for k in LOCALES}, "x-default": BASE}
    data = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)[1])
    assert data["url"] == BASE + locale + "/" and data["inLanguage"] == locale
    assert data["softwareVersion"] == VERSION and data["downloadUrl"] == ISO
    assert doc.links.count(ISO) == 2 and doc.links.count(SUMS) == 1, (locale, "release links")
    # Reject accidental alternate release links, including valid-looking stale assets.
    assert {link for link in doc.links if "/releases/download/" in link
            and (link.endswith(".iso") or link.endswith("/SHA256SUMS"))} == {ISO, SUMS}
    assert {'de': 'Von Lioh Möller', 'en': 'By Lioh Möller', 'fr': 'Par Lioh Möller', 'it': 'Di Lioh Möller', 'es': 'De Lioh Möller', 'nl': 'Door Lioh Möller', 'pt': 'Por Lioh Möller', 'ja': '制作：Lioh Möller'}[locale] in page.read_text()
    assert page.read_text().count('class="brand-credit"') == 1
    assert {"discover", "installation", "technology", "screenshots", "install-warning", "support", "support-title", "tuxnews", "tuxnews-title", "apps", "programmes", "programmes-title", "kde-connect", "kde-connect-title", "image-viewer", "image-viewer-title"} <= doc.ids
    assert {"#support", "https://liberapay.com/Lioh/", "https://www.paypal.com/donate/?hosted_button_id=ZDGRBW8FZWWQS", "taler://pay-template/my.taler-ops.ch/instances/liohmoeller/donate", "https://kde.org/donate/"} <= set(doc.links)
    assert {"#tuxnews", "https://www.patreon.com/tuxnews"} <= set(doc.links)
    assert LOCALES[locale]["patreon_cta"] in page.read_text()
    assert len(doc.images) >= 13
    assert page.read_text().count('class="programme"') == len(PROGRAMME_IMAGES)
    assert LOCALES[locale]["programmes_heading"] in page.read_text()
    assert LOCALES[locale]["kde_connect_heading"] in page.read_text()
    assert LOCALES[locale]["kde_connect_link"] in page.read_text()
    assert {"https://kdeconnect.kde.org/", "https://tuxphone.spacefun.ch/"} <= set(doc.links)
    assert "#apps" in doc.links and "#programmes" not in doc.links
    assert LOCALES[locale]["image_viewer_title"] in page.read_text()
    images = [(page.parent / src).resolve().relative_to(OUT).as_posix() for src in doc.images]
    for asset in PROGRAMME_IMAGES:
        assert images.count(asset) == 1, (locale, asset)
    assert sum((page.parent / src).resolve() == OUT / RESTORE_IMAGE
               for src in doc.links if not urlsplit(src).scheme and urlsplit(src).path) == 1
    for url in doc.links:
        ref = urlsplit(url)
        if ref.scheme:
            continue
        target = (page.parent / unquote(ref.path)).resolve() if ref.path else page
        assert target.is_relative_to(OUT), (page, url)
        if target.is_dir():
            target /= "index.html"
        assert target.is_file(), (page, url)
        if ref.fragment and target.suffix == ".html":
            assert ref.fragment in Document(target).ids, (page, url)
    for src in doc.images:
        asset = (page.parent / src).resolve()
        original = ROOT / asset.relative_to(OUT)
        assert asset.read_bytes() == original.read_bytes(), asset
    readme = (ROOT / LOCALES[locale]["file"]).read_text()
    expected = re.findall(r"!\[[^\]]*\]\((docs/screenshots/installer-[^)]+)\)", readme)
    actual = [(page.parent / src).resolve().relative_to(OUT).as_posix()
              for src in doc.images if "docs/screenshots/installer-" in src]
    assert expected and actual == expected, (locale, expected, actual)
    actual_lightboxes = [(page.parent / src).resolve().relative_to(OUT).as_posix() for src in doc.lightboxes]
    expected_lightboxes = {*expected, *PROGRAMME_IMAGES, RESTORE_IMAGE, *(path for path, _ in overview(locale)["gallery"])}
    assert set(actual_lightboxes) == expected_lightboxes
    assert len(actual_lightboxes) == len(expected_lightboxes)
    for other in LOCALES.values():
        if other["file"] != LOCALES[locale]["file"]:
            assert f"]({other['file']})" in readme
def main():
    check_locales(LOCALES)
    for locale, page in [("en", OUT / "index.html"), *((l, OUT / l / "index.html") for l in LOCALES)]:
        check_page(locale, page)
    import xml.etree.ElementTree as ET
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    urls = [el.text for el in ET.parse(OUT / "sitemap.xml").findall("s:url/s:loc", ns)]
    assert urls == [BASE + lang + "/" for lang in LOCALES]
    print("PASS: 8 locales plus fallback, localized content, metadata and signed-release links, ARIA references, local links, original screenshots and sitemap")


if __name__ == "__main__":
    main()

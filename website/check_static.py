#!/usr/bin/env python3
"""Check language coverage, static links and byte-identical image assets."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
from build import PROGRAMME_IMAGES, RESTORE_IMAGE
import json
import re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "_site"
LOCALES = json.loads((ROOT / "website/locales.json").read_text())
assert set(LOCALES) == {"de", "en", "fr", "it", "es", "nl", "pt", "ja"}

class Document(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids, self.links, self.images, self.lightboxes = set(), [], [], []
        self.lang = None
        self.feed(path.read_text())

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a["lang"]
        if "id" in a:
            assert a["id"] not in self.ids
            self.ids.add(a["id"])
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

for locale, page in [("en", OUT / "index.html"), *((l, OUT / l / "index.html") for l in LOCALES)]:
    doc = Document(page)
    assert doc.lang == locale
    assert {'de': 'Von Lioh Möller', 'en': 'By Lioh Möller', 'fr': 'Par Lioh Möller', 'it': 'Di Lioh Möller', 'es': 'De Lioh Möller', 'nl': 'Door Lioh Möller', 'pt': 'Por Lioh Möller', 'ja': '制作：Lioh Möller'}[locale] in page.read_text()
    assert page.read_text().count('class="brand-credit"') == 1
    assert {"discover", "installation", "technology", "screenshots", "status", "support", "support-title", "tuxnews", "tuxnews-title", "apps", "programmes", "programmes-title", "kde-connect", "kde-connect-title", "image-viewer", "image-viewer-title"} <= doc.ids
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
    from build import overview
    expected_lightboxes = {*expected, *PROGRAMME_IMAGES, RESTORE_IMAGE, *(path for path, _ in overview(locale)["gallery"])}
    assert set(actual_lightboxes) == expected_lightboxes
    assert len(actual_lightboxes) == len(expected_lightboxes)
    for other in LOCALES.values():
        if other["file"] != LOCALES[locale]["file"]:
            assert f"]({other['file']})" in readme
print("PASS: 8 locales plus fallback, local links and anchors, original screenshot bytes, README language links")

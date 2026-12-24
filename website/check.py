#!/usr/bin/env python3
"""Check generated Pages at the project subpath using a real Chromium browser."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import urlparse
import json
import os
import shutil

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
from build import ISO, SUMS, LOCALES, WALLPAPER, PROGRAMME_IMAGES, RESTORE_IMAGE, overview

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass

def main():
    with TemporaryDirectory() as tmp:
        shutil.copytree(ROOT / "_site", Path(tmp) / "TuxOS")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=tmp))
        Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}/TuxOS/"
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
                errors = []
                for locale in LOCALES:
                    d = overview(locale)
                    context = browser.new_context(locale=locale, viewport={"width": 1440, "height": 900})
                    page = context.new_page()
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    response = page.goto(base + locale + "/")
                    assert response.status == 200
                    for selector in (".hero-copy .primary", "#detail-0 .primary"):
                        assert page.locator(selector).evaluate("""a => {
                            const box = a.getBoundingClientRect();
                            const icon = a.querySelector('.download-arrow').getBoundingClientRect();
                            return Math.abs(icon.y + icon.height/2 - box.y - box.height/2) < 1;
                        }""")
                    download = page.locator('#detail-0 .primary')
                    assert download.get_attribute("href") == ISO
                    assert page.locator(".hero-copy .primary").get_attribute("href") == ISO
                    assert page.locator("#detail-0 .checksums").get_attribute("href") == SUMS
                    assert download.evaluate("a => a.scrollWidth <= a.clientWidth + 1")
                    assert page.locator("html").get_attribute("lang") == locale
                    assert page.locator("h1").text_content() == d["tagline"]
                    assert page.locator("h1 em").count() == 1
                    assert page.locator(".laptop-screen img").get_attribute("src") == "../" + WALLPAPER
                    assert d["warning"] in page.locator(".status").inner_text()
                    assert page.locator(".gallery img").count() == len(d["gallery"])
                    programme_section = page.locator("#programmes")
                    assert programme_section.locator("h2").inner_text() == d["programmes_heading"]
                    assert programme_section.locator("article h3").all_text_contents() == [a["title"] for a in d["programmes_apps"]]
                    assert [img.get_attribute("src") for img in programme_section.locator("img").all()] == ["../" + path for path in PROGRAMME_IMAGES]
                    assert [img.get_attribute("alt") for img in programme_section.locator("img").all()] == [a["alt"] for a in d["programmes_apps"]]
                    assert programme_section.locator(".programme-extra a").get_attribute("href") == "../" + RESTORE_IMAGE
                    assert page.locator("#installation img").count() == 8
                    assert page.locator(".technical").count() == 1
                    assert not page.locator(".technical").evaluate("el => el.open")
                    page.locator(".technical summary").click()
                    assert [img.get_attribute("src") for img in page.locator(".gallery img").all()] == ["../" + path for path, _ in d["gallery"]]
                    assert page.locator(".brand img").get_attribute("src").endswith("branding/icons/256x256/tuxos.png")
                    support = page.locator("#support")
                    assert support.locator("h2").inner_text() == d["support"]
                    assert support.locator('a[href^="https://www.paypal.com/donate/"]').inner_text() == d["support_paypal"]
                    assert support.locator('a.primary[href="https://liberapay.com/Lioh/"]').inner_text() == d["support_liberapay"]
                    assert support.locator('a[href^="taler:"]').inner_text() == d["support_taler"]
                    support.locator("summary").click()
                    assert support.locator("details").evaluate("el => el.open")
                    assert "IBAN:" in support.locator("details p").inner_text()
                    for size in (1440, 1024, 390, 320):
                        page.set_viewport_size({"width": size, "height": 900})
                        page.evaluate("document.fonts.ready")
                        assert programme_section.locator(".programme-grid").evaluate("el => getComputedStyle(el).gridTemplateColumns.split(' ').length") == (1 if size <= 740 else 2), (locale, size)
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (locale, size)
                        for img in page.locator("img").all():
                            img.scroll_into_view_if_needed()
                            page.wait_for_function("src => [...document.images].filter(i => i.getAttribute('src') === src).every(i => i.complete && i.naturalWidth > 0)", arg=img.get_attribute("src"))
                    page.locator("header").scroll_into_view_if_needed()
                    page.locator(".languages summary").click()
                    assert page.locator(".language-menu a").count() == len(LOCALES)
                    assert page.locator(".language-menu [aria-current=page]").inner_text() == d["name"]
                    for anchor in page.locator("a[href]").all():
                        href = anchor.get_attribute("href")
                        if href.startswith("#"):
                            assert page.locator(href).count() == 1, (locale, href)
                        elif not urlparse(href).scheme:
                            url = anchor.evaluate("el => el.href")
                            assert context.request.get(url).ok, (locale, url)
                    page.keyboard.press("Escape")
                    assert not page.locator(".languages").evaluate("el => el.open")
                    page.locator(".languages summary").click()
                    target = "ja" if locale != "ja" else "de"
                    page.locator(f'.language-menu a[hreflang="{target}"]').click()
                    page.wait_for_url(base + target + "/")
                    context.close()
                for pref, expected in (("de-CH","de"), ("pt-BR","pt"), ("ja-JP","ja"), ("sv-SE","en")):
                    context = browser.new_context(locale=pref)
                    page = context.new_page()
                    page.goto(base)
                    page.wait_for_url(base + expected + "/")
                    # A manually chosen language URL must not redirect.
                    page.goto(base + "fr/")
                    assert page.url == base + "fr/"
                    context.close()
                context = browser.new_context(java_script_enabled=False)
                page = context.new_page()
                page.goto(base)
                assert page.locator("h1").text_content() == overview("en")["tagline"]
                page.locator(".languages summary").click()
                page.locator('.language-menu a[hreflang="de"]').click()
                page.wait_for_url(base + "de/")
                context.close()
                assert not errors, errors
                browser.close()
        finally:
            server.shutdown()
    print("PASS: 8 locales, 4 viewport widths, local links, images, locale detection, language selector and no-JS navigation")

if __name__ == "__main__":
    main()

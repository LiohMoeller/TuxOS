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

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
from build import ISO, SUMS, LOCALES, WALLPAPER, PROGRAMME_IMAGES, RESTORE_IMAGE, overview

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass

def check_viewer(page, d, selector, open_method, close_method, capture=None):
    opener = page.locator(selector).first
    url = page.url
    expected_url = opener.evaluate("a => a.href")
    expected_alt = opener.evaluate("a => a.dataset.imageAlt ?? a.querySelector('img').alt")
    if open_method == "keyboard":
        opener.focus()
        opener.press("Enter")
    elif open_method == "touch":
        opener.tap()
    else:
        opener.click()
    viewer = page.locator("#image-viewer")
    close = viewer.locator("button")
    image = viewer.locator("img")
    expect(viewer).to_be_visible()
    expect(viewer.locator("#image-viewer-title")).to_have_text(d["image_viewer_title"])
    # The accessible name remains but no visible title/header consumes space.
    assert viewer.get_attribute("aria-labelledby") == "image-viewer-title"
    assert viewer.locator("#image-viewer-title").evaluate("el => el.getBoundingClientRect().width <= 1 && el.getBoundingClientRect().height <= 1")
    assert viewer.locator("form").evaluate("el => getComputedStyle(el).position === 'absolute'")
    expect(close).to_be_focused()
    expect(image).to_have_attribute("alt", expected_alt)
    assert page.url == url and image.evaluate("img => img.src") == expected_url
    page.wait_for_function("img => img.complete && img.naturalWidth > 0", arg=image.element_handle())
    assert image.evaluate("""img => {
        const b = img.getBoundingClientRect();
        return b.x >= 0 && b.y >= 0 && b.right <= innerWidth + 1 &&
            b.bottom <= innerHeight + 1 && b.width > 0 && b.height > 0 &&
            Math.abs(b.width / b.height - img.naturalWidth / img.naturalHeight) < .02;
    }"""), (selector, page.viewport_size)
    assert close.evaluate("""el => {
        const b = el.getBoundingClientRect();
        const img = el.closest("dialog").querySelector("img").getBoundingClientRect();
        const dialog = el.closest("dialog").getBoundingClientRect();
        return b.width === 48 && b.height === 48 && b.bottom <= innerHeight &&
            b.left >= img.left && b.top >= img.top &&
            b.right <= img.right && b.bottom <= img.bottom &&
            Math.abs(img.right - b.right - 6) < 2 && Math.abs(b.top - img.top - 6) < 2 &&
            Math.abs(dialog.height - img.height) < 2 && Math.abs(dialog.width - img.width) < 2;
    }"""), (selector, page.viewport_size)
    assert close.evaluate("el => getComputedStyle(el).fontSize === '30px'")
    if capture and os.environ.get("TUXOS_SCREENSHOT_DIR"):
        path = Path(os.environ["TUXOS_SCREENSHOT_DIR"]) / capture
        path.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(path))
    if close_method == "escape":
        page.keyboard.press("Escape")
    elif close_method == "backdrop":
        # The dialog is centered away from the viewport edges.
        page.mouse.click(1, 1)
    elif close_method == "touch":
        # A real tap near the edge of the generous target, not just its center.
        close.tap(position={"x": 6, "y": 24})
    else:
        close.click()
    expect(viewer).not_to_be_visible()
    expect(opener).to_be_focused()
    expect(image).to_have_count(0)
    assert page.url == url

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
                    context = browser.new_context(locale=locale, viewport={"width": 1440, "height": 900}, has_touch=True)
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
                    programme_section = page.locator("#apps")
                    assert programme_section.locator("h2").inner_text() == d["programmes_heading"]
                    assert programme_section.locator("article h3").all_text_contents() == [a["title"] for a in d["programmes_apps"]]
                    assert [img.get_attribute("src") for img in programme_section.locator("img").all()] == ["../" + path for path in PROGRAMME_IMAGES]
                    assert [img.get_attribute("alt") for img in programme_section.locator("img").all()] == [a["alt"] for a in d["programmes_apps"]]
                    assert programme_section.locator(".programme-extra a").get_attribute("href") == "../" + RESTORE_IMAGE
                    assert page.locator('header a[href="#apps"]').count() == 1
                    kde_connect = page.locator("#kde-connect")
                    assert kde_connect.locator("h2").inner_text() == d["kde_connect_heading"]
                    assert kde_connect.locator("p").first.inner_text() == d["kde_connect_description"]
                    assert kde_connect.locator('a[href="https://tuxphone.spacefun.ch/"]').inner_text() == "Tuxphone"
                    assert kde_connect.locator('a[href="https://kdeconnect.kde.org/"]').inner_text() == d["kde_connect_link"] + " ↗"
                    for width in (320, 390, 1440):
                        page.set_viewport_size({"width": width, "height": 740})
                        kde_connect.scroll_into_view_if_needed()
                        assert kde_connect.evaluate("""el => [el, ...el.querySelectorAll('*')].every(
                            node => { const r = node.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 1; })""")
                    page.set_viewport_size({"width": 1440, "height": 900})
                    assert page.locator("#apps #programmes").count() == 1
                    assert page.locator("#programmes").evaluate("el => Math.abs(el.getBoundingClientRect().top - el.parentElement.getBoundingClientRect().top) < 1")
                    # Both new and previous public links land at the same heading.
                    for anchor in ("#apps", "#programmes"):
                        page.goto(base + locale + "/" + anchor)
                        page.wait_for_function("Math.abs(document.querySelector('#apps').getBoundingClientRect().top - 24) <= 2")
                    assert page.locator("#installation img").count() == 8
                    assert page.locator('a[aria-controls="image-viewer"] img').count() == 14
                    assert page.locator('a[aria-controls="image-viewer"]').count() == 15
                    assert page.locator('.brand[aria-controls="image-viewer"], .cosmos[aria-controls="image-viewer"]').count() == 0
                    check_viewer(page, d, '#apps .programme>a', 'keyboard', 'escape')
                    check_viewer(page, d, '.gallery a', 'click', 'backdrop')
                    check_viewer(page, d, '#installation a[aria-controls="image-viewer"]', 'click', 'button')
                    check_viewer(page, d, '.programme-extra a', 'click', 'escape')
                    page.set_viewport_size({"width": 390, "height": 740})
                    check_viewer(page, d, '#apps .programme:nth-child(2)>a', 'touch', 'touch',
                                 capture="TuxOS-Lightbox-Touch.png" if locale == "de" else None)
                    page.set_viewport_size({"width": 320, "height": 480})
                    check_viewer(page, d, '.programme-extra a', 'touch', 'touch')
                    # Height-constrained landscape: close must still overlap the image's corner.
                    page.set_viewport_size({"width": 740, "height": 390})
                    check_viewer(page, d, '#apps .programme:nth-child(2)>a', 'touch', 'touch',
                                 capture="TuxOS-Lightbox-Landscape.png" if locale == "de" else None)
                    assert page.locator(".technical").count() == 1
                    assert not page.locator(".technical").evaluate("el => el.open")
                    page.locator(".technical summary").click()
                    assert [img.get_attribute("src") for img in page.locator(".gallery img").all()] == ["../" + path for path, _ in d["gallery"]]
                    assert page.locator(".brand img").get_attribute("src").endswith("branding/icons/256x256/tuxos.png")
                    support = page.locator("#support")
                    assert support.locator("h2").inner_text() == d["support"]
                    patreon = support.locator("#tuxnews")
                    assert patreon.locator("h3").inner_text() == "TuxNews · Patreon"
                    assert patreon.locator("p").inner_text() == d["patreon_description"]
                    assert patreon.locator("a.primary").inner_text() == d["patreon_cta"]
                    assert patreon.locator("a.primary").get_attribute("href") == "https://www.patreon.com/tuxnews"
                    assert page.locator('header a[href="#tuxnews"]').count() == 1
                    for width in (320, 390, 1440):
                        page.set_viewport_size({"width": width, "height": 740})
                        patreon.scroll_into_view_if_needed()
                        assert patreon.evaluate("""el => [el, ...el.querySelectorAll('*')].every(node => {
                            const r = node.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 1;
                        })""")
                        assert patreon.locator("a.primary").evaluate("el => el.getBoundingClientRect().height >= 44")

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
                        for img in page.locator("img[src]").all():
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
                image_link = page.locator('#apps .programme>a').first
                image_url = image_link.evaluate("a => a.href")
                image_link.click()
                page.wait_for_url(image_url)
                context.close()
                assert not errors, errors
                browser.close()
        finally:
            server.shutdown()
    print("PASS: 8 locales, 4 viewport widths, local links, images, locale detection, language selector, native screenshot viewer, keyboard/backdrop/touch close, legacy anchor and no-JS navigation")

if __name__ == "__main__":
    main()

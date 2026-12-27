#!/usr/bin/env python3
"""Build static multilingual pages from the repository READMEs."""
from pathlib import Path
import hashlib
import html
import json
import os
import re
import shutil
import subprocess

AUTHOR_CREDIT = {'de': 'Von Lioh Möller', 'en': 'By Lioh Möller', 'fr': 'Par Lioh Möller', 'it': 'Di Lioh Möller', 'es': 'De Lioh Möller', 'nl': 'Door Lioh Möller', 'pt': 'Por Lioh Möller', 'ja': '制作：Lioh Möller'}

ROOT = Path(__file__).resolve().parents[1]
CSS_VERSION = hashlib.sha256((ROOT / "website/site.css").read_bytes()).hexdigest()[:12]
OUT = ROOT / "_site"
REPO = "https://github.com/LiohMoeller/TuxOS"
VERSION = os.environ.get("TUXOS_ISO_VERSION", "20261221054058")
if not re.fullmatch(r"[0-9]{14}", VERSION):
    raise ValueError("Invalid ISO release version")
ASSETS = f"{REPO}/releases/download/iso-amd64-{VERSION}"
ISO_ASSET = os.environ.get("TUXOS_ISO_ASSET", f"TuxOS-{VERSION}.iso")
if ISO_ASSET not in {f"TuxOS-{VERSION}.iso", f"TuxOS-{VERSION[:8]}-{VERSION[8:]}.iso"}:
    raise ValueError("ISO filename does not match release version")
ISO = f"{ASSETS}/{ISO_ASSET}"
SUMS = f"{ASSETS}/SHA256SUMS"
BASE = "https://liohmoeller.github.io/TuxOS/"
LOCALES = json.loads((ROOT / "website/locales.json").read_text())
ICON = "branding/icons/256x256/tuxos.png"
WALLPAPER = "branding/wallpaper/tuxos-saturn-4k.jpg"
PROGRAMME_IMAGES = (
    "website/screenshots/programmes/welcome.png",
    "docs/screenshots/desktop-current/tuxupdate.png",
    "website/screenshots/programmes/backup.png",
    "website/screenshots/programmes/users.png",
)
RESTORE_IMAGE = "website/screenshots/programmes/restore.png"
LIGHTBOX_ATTRS = 'aria-haspopup="dialog" aria-controls="image-viewer"'
SCREENSHOT_LINK = re.compile(r"!?\[([^\]]+)\]\((docs/screenshots/[^)]+)\)")

def esc(value):
    return html.escape(value, quote=True)

def render(markdown, prefix):
    # Pages serve images locally; technical source documents remain on GitHub.
    def link(m):
        target = m.group(1)
        if target.startswith(("https://", "http://", "#", "mailto:")):
            return m.group(0)
        if target.startswith("docs/screenshots/"):
            return "](" + prefix + target + ")"
        if not (ROOT / target).is_file():
            raise ValueError(f"Missing relative link: {target}")
        return "](" + REPO + "/blob/main/" + target + ")"
    markdown = re.sub(r"\]\(([^)]+)\)", link, markdown)
    rendered = subprocess.run(["pandoc", "--from=gfm", "--to=html5", "--wrap=none"],
                          input=markdown, text=True, capture_output=True, check=True).stdout.replace("<img ", '<img loading="lazy" width="1280" height="800" ')
    # Give the actual installer screenshots the same original-image fallback
    # as the gallery, without turning branding or decorative images into links.
    return re.sub(r'<img [^>]*src="([^"]*docs/screenshots/installer-[^"]+)"[^>]*>',
                  lambda m: f'<a href="{m.group(1)}" {LIGHTBOX_ATTRS}>{m.group(0)}</a>', rendered)

def overview(lang):
    """Read the short visitor-facing introduction directly from the README."""
    d = dict(LOCALES[lang])
    readme = (ROOT / d["file"]).read_text()
    lead = readme.split("\n## ", 1)[0].strip().split("\n\n")
    d["tagline"] = lead[1].removeprefix("**").removesuffix("**")
    d["intro"] = re.sub(r"\*\*([^*]+)\*\*", r"\1", " ".join(lead[3:]))
    d["intro"] = d["intro"].replace("[Tuxphone](https://tuxphone.spacefun.ch/)", "Tuxphone")
    status = re.search(r"^> \[!WARNING\]\n((?:> [^\n]+(?:\n|$))+)", readme, re.M)
    assert status, "Missing development warning"
    status = " ".join(line.removeprefix("> ") for line in status.group(1).splitlines())
    status = re.sub(r"\*\*([^*]+)\*\*", r"\1", status)
    d["warning"] = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", status).strip()
    d["images"] = [(path, caption) for caption, path in SCREENSHOT_LINK.findall(readme)]
    d["gallery"] = [(path, caption) for path, caption in d["images"] if not path.startswith("docs/screenshots/installer-")]
    assert len(d["gallery"]) >= 3 and d["warning"] and d["intro"] and d["tagline"]
    # Tuxupdate is highlighted in the programme section instead of appearing twice.
    d["gallery"] = [(path, caption) for path, caption in d["gallery"] if path not in PROGRAMME_IMAGES]
    assert len(d["programmes_apps"]) == len(PROGRAMME_IMAGES)
    return d

def page(lang, prefix, auto=False):
    d = overview(lang)
    watch, close = {
        "de": ("Tour ansehen", "Schliessen"), "en": ("Watch tour", "Close"),
        "fr": ("Voir la visite", "Fermer"), "it": ("Guarda il tour", "Chiudi"),
        "es": ("Ver recorrido", "Cerrar"), "nl": ("Bekijk de rondleiding", "Sluiten"),
        "pt": ("Ver tour", "Fechar"), "ja": ("ツアーを見る", "閉じる"),
    }[lang]
    tour_link = f'href="{prefix}tour-{lang}.mp4" aria-haspopup="dialog" aria-controls="tour"'
    readme = (ROOT / d["file"]).read_text()
    parts = re.split(r"\n## ", readme)
    assert len(parts) >= 4
    # Read all visitor-facing content directly from the README. The first
    # three intro paragraphs carry the tagline, language links and summary.
    assert d["intro"]
    nav = "".join(f'<a href="{prefix}{code}/" hreflang="{code}" lang="{code}"'
                  + (' aria-current="page"' if code == lang else '') + f'>{esc(v["name"])}</a>'
                  for code, v in LOCALES.items())
    alternates = "".join(f'<link rel="alternate" hreflang="{k}" href="{BASE}{k}/">\n' for k in LOCALES)
    cards = "".join(f'<div class="feature"><h2>{esc(d[f"f{i}"])}</h2><p>{esc(d[f"d{i}"])}</p></div>' for i in range(1,4))
    first, sep, last = d["tagline"].partition(". ")
    if sep:
        first += "."
    else:
        first, last = d["tagline"].split(" Linux ", 1)
        last = "Linux " + last
    overview_html = esc(d["intro"]).replace("Tuxphone", '<a href="https://tuxphone.spacefun.ch/">Tuxphone</a>', 1)
    kde_connect_html = esc(d["kde_connect_description"]).replace("Tuxphone", '<a href="https://tuxphone.spacefun.ch/">Tuxphone</a>', 1)
    gallery = ""
    for path, caption in d["gallery"]:
        gallery += f'<figure><a href="{prefix}{path}" {LIGHTBOX_ATTRS}><img src="{prefix}{path}" alt="{esc(caption)}" width="1280" height="800" loading="lazy"></a><figcaption>{esc(caption)}</figcaption></figure>'
    programmes = ""
    for app, path in zip(d["programmes_apps"], PROGRAMME_IMAGES):
        extra = ""
        if path == PROGRAMME_IMAGES[2]:
            extra = f'<p class="programme-extra"><a href="{prefix}{RESTORE_IMAGE}" {LIGHTBOX_ATTRS} data-image-alt="{esc(d["programmes_restore_alt"])}">{esc(d["programmes_restore"])} ↗</a></p>'
        programmes += (
            f'<article class="programme"><a href="{prefix}{path}" {LIGHTBOX_ATTRS}>'
            f'<img src="{prefix}{path}" alt="{esc(app["alt"])}" width="1280" height="800" loading="lazy"></a>'
            f'<div class="programme-copy"><h3>{esc(app["title"])}</h3>'
            f'<p>{esc(app["description"])}</p>{extra}</div></article>')
    details = ""
    arrow = ('<svg class="download-arrow" width="20" height="20" viewBox="0 0 20 20" '
             'aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.6" '
             'stroke-linecap="round" stroke-linejoin="round">'
             '<path d="M2 10H18M11.5 3.5L18 10L11.5 16.5"/></svg>')
    download = ""
    technical = ""
    for i, part in enumerate(parts[1:]):
        heading, _, body = part.partition("\n")
        if i == 4:
            details += '<div id="technology"></div>'
        # Keep installer screenshots next to their instructions; other images have a gallery.
        body = re.sub(r"^!\[[^]]+\]\(docs/screenshots/(?!installer-)[^)]+\)\s*$", "", body, flags=re.M)
        body = re.sub(r"^> \[!WARNING\]\n(?:> [^\n]+(?:\n|$))+", "", body, flags=re.M)
        if i == len(parts[1:]) - 1:
            # Detailed QEMU instructions are intentionally secondary for desktop users.
            technical = f'<details class="prose technical" id="detail-{i}"><summary>{esc(heading)}</summary>{render(body,prefix)}</details>'
        elif i == 0:
            latest = f'{REPO}/releases/latest'
            labels = re.search(r"\*\*\[([^\]]+) · ([^\]]+)\]\(" + re.escape(latest) + r"\)\*\* · \[([^\]]+)\]", body)
            if not labels:
                raise ValueError(f"Missing download labels in {lang}")
            button, sums, archive = map(esc, labels.groups())
            actions = (f'<div class="actions"><a class="primary" href="{ISO}">{button}{arrow}</a>'
                       f'<a class="checksums" href="{SUMS}">{sums}</a>'
                       f'<a href="{REPO}/releases">{archive}</a></div>')
            html_body = render(body[:labels.start()], prefix) + actions
            download = f'<section class="prose download" id="detail-0"><h2>{esc(heading)}</h2>{html_body}</section>'
        else:
            section_id = "installation" if i == 1 else f"detail-{i}"
            section_class = "prose installation" if i == 1 else "prose"
            details += f'<section class="{section_class}" id="{section_id}"><h2>{esc(heading)}</h2>{render(body,prefix)}</section>'
    schema = json.dumps({
        "@context": "https://schema.org", "@type": "SoftwareApplication",
        "@id": BASE + "#software", "name": "TuxOS", "url": BASE + lang + "/",
        "description": d["intro"], "inLanguage": lang,
        "applicationCategory": "UtilitiesApplication", "operatingSystem": "Debian Linux",
        "image": BASE + "social.jpg", "sameAs": REPO,
        "softwareVersion": VERSION, "downloadUrl": ISO,
        "softwareRequirements": "x86-64; see the current installation documentation.",
    }, ensure_ascii=True).replace("<", r"\u003c")
    return f"""<!doctype html>
<html lang="{lang}"{' data-auto-language="true"' if auto else ''}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{esc(d['intro'])}">
<meta name="theme-color" content="#090e19">
<title>TuxOS – {esc(d['tagline'])}</title>
<meta property="og:type" content="website">
<meta property="og:site_name" content="TuxOS">
<meta property="og:title" content="TuxOS – {esc(d['tagline'])}">
<meta property="og:description" content="{esc(d['intro'])}">
<meta property="og:url" content="{BASE}{lang}/">
<meta property="og:image" content="{BASE}social.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="TuxOS · Debian · KDE Plasma">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{BASE}social.jpg">
<link rel="canonical" href="{BASE}{lang}/">
{alternates}<link rel="alternate" hreflang="x-default" href="{BASE}">
<link rel="icon" type="image/png" href="{prefix}{ICON}">
<link rel="stylesheet" href="{prefix}site.css?v={CSS_VERSION}">
<script type="application/ld+json">{schema}</script>
<script src="{prefix}site.js?v={CSS_VERSION}" defer></script>
</head>
<body>
<header class="shell">
<a class="brand" href="{prefix}{lang}/"><img src="{prefix}{ICON}" width="52" height="52" alt=""><span class="brand-label"><span>TUXOS</span><span class="brand-credit">{esc(AUTHOR_CREDIT[lang])}</span></span></a>
<nav class="nav" aria-label="{esc(d['discover'])}">
<a href="#detail-0">{esc(d['download'])}</a><a href="#installation">{esc(d['install'])}</a><a href="#discover">{esc(d['discover'])}</a><a href="#apps">{esc(d['programmes_nav'])}</a><a href="#support">{esc(d['support'])}</a><a href="#tuxnews">TuxNews</a><a href="https://spacefun.ch/community">Spacefun Community ↗</a></nav>
<details class="languages"><summary>{esc(d['name'])}<span class="sr-only"> · {esc(d['language'])}</span></summary><div class="language-menu">{nav}</div></details>
</header>
<dialog id="tour" aria-labelledby="tour-title">
<form method="dialog"><strong id="tour-title">TuxOS · {watch}</strong><button aria-label="{close}" autofocus>×</button></form>
<video controls playsinline preload="none" aria-labelledby="tour-title"></video>
</dialog>
<dialog id="image-viewer" aria-labelledby="image-viewer-title">
<span class="sr-only" id="image-viewer-title">{esc(d['image_viewer_title'])}</span>
<form method="dialog"><button aria-label="{esc(close)}" autofocus>×</button></form>
<div class="image-viewer-body"></div>
</dialog>
<main>
<section class="hero shell" aria-labelledby="title">
<div class="hero-copy">
<p class="platform">Debian · KDE Plasma · Immutable</p>
<h1 id="title"><span>{esc(first)}</span> <em>{esc(last)}</em></h1>
<p class="intro">{esc(d['hero_intro'])}</p>
<div class="actions"><a class="primary" href="{ISO}">{button}{arrow}</a>
<a class="watch" {tour_link}><span class="play" aria-hidden="true"></span>{watch} <small>0:28</small></a></div>
</div>
<a class="cosmos" {tour_link} aria-label="{watch} · TuxOS"><div class="laptop"><div class="laptop-screen"><img src="{prefix}{WALLPAPER}" alt="" width="3840" height="2160" fetchpriority="high"><span class="play" aria-hidden="true"></span></div><div class="laptop-base" aria-hidden="true"></div></div></a>
</section>
<div class="shell">
<section id="discover" aria-label="{esc(d['discover'])}"><div class="features">{cards}</div></section>
<section class="status" aria-labelledby="status"><h2 id="status">{esc(d['status'])}</h2><p>{esc(d['warning'])}</p></section>
{download}
<p class="overview">{overview_html}</p>
<section class="programmes" id="apps" aria-labelledby="programmes-title">
<span id="programmes" class="anchor-alias" aria-hidden="true"></span>
<h2 id="programmes-title">{esc(d['programmes_heading'])}</h2>
<p class="programmes-intro">{esc(d['programmes_intro'])}</p>
<div class="programme-grid">{programmes}</div>
</section>
<section class="prose" id="kde-connect" aria-labelledby="kde-connect-title">
<h2 id="kde-connect-title">{esc(d['kde_connect_heading'])}</h2>
<p>{kde_connect_html}</p>
<p><a href="https://kdeconnect.kde.org/">{esc(d['kde_connect_link'])} ↗</a></p>
</section>
<section class="screens" id="screenshots"><div class="section-title"><h2>{esc(d['screens'])}</h2></div><div class="gallery">{gallery}</div></section>
<div class="documentation">{details}
<section class="support prose" id="support" aria-labelledby="support-title">
<h2 id="support-title">{esc(d['support'])}</h2>
<p><strong>{esc(d['support_appeal'])}</strong> {esc(d['support_why'])}</p>
<article class="patreon-support" id="tuxnews" aria-labelledby="tuxnews-title">
<h3 id="tuxnews-title">TuxNews · Patreon</h3>
<p>{esc(d['patreon_description'])}</p>
<a class="primary" href="https://www.patreon.com/tuxnews">{esc(d['patreon_cta'])}</a>
</article>
<div class="actions"><a class="primary" href="https://www.paypal.com/donate/?hosted_button_id=ZDGRBW8FZWWQS">{esc(d['support_paypal'])}</a>
<a class="primary" href="https://liberapay.com/Lioh/">{esc(d['support_liberapay'])}</a>
<a href="taler://pay-template/my.taler-ops.ch/instances/liohmoeller/donate">{esc(d['support_taler'])}</a></div>
<details><summary>{esc(d['support_bank'])}</summary>
<p>{esc(d['support_holder'])}: LIOH MÖLLER<br>IBAN: DE66 1001 1001 2629 7105 30<br>BIC: NTSBDEB1XXX</p></details>
<p><a href="https://kde.org/donate/">{esc(d['support_kde'])} ↗</a></p>
</section>
{technical}</div>
</div>
</main>
<footer class="shell"><span>TUXOS · <a href="{REPO}/blob/main/LICENSE">GPL-3.0-or-later</a></span><a href="#technology">{esc(d['tech'])}</a><a href="{REPO}">GitHub</a><a href="{REPO}/blob/main/{d['file']}">README</a><a href="{REPO}/issues">{esc(d['contribute'])}</a></footer>
</body></html>
"""

def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for asset in ["site.css", "site.js", "social.jpg"]:
        shutil.copy2(ROOT / "website" / asset, OUT / asset)
    for asset in {ICON, WALLPAPER, *PROGRAMME_IMAGES, RESTORE_IMAGE,
                  *(path for lang in LOCALES for path, _ in overview(lang)["images"])}:
        target = OUT / asset
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / asset, target)
    for lang in LOCALES:
        shutil.copy2(ROOT / "website" / f"tour-{lang}.mp4", OUT)
        dest = OUT / lang
        dest.mkdir()
        (dest / "index.html").write_text(page(lang, "../"), encoding="utf-8")
    (OUT / "index.html").write_text(page("en", "", auto=True), encoding="utf-8")
    (OUT / ".nojekyll").touch()
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' +
        "".join(f"<url><loc>{BASE}{lang}/</loc></url>" for lang in LOCALES) + "</urlset>\n")
    (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: " + BASE + "sitemap.xml\n", encoding="utf-8")
    (OUT / "llms.txt").write_text("# TuxOS\n\n" + overview("en")["intro"] + "\n\n## Development status\n\n" + overview("en")["warning"] + "\n\n## Downloads\n\n- [Website](" + BASE + ")\n- [ISO](" + ISO + ")\n- [SHA256 checksums](" + SUMS + ")\n- [Source and documentation](" + REPO + ")\n", encoding="utf-8")
    print(f"Built {len(LOCALES)} language pages in {OUT}")

if __name__ == "__main__":
    build()

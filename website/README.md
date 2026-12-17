# TuxOS project website

The eight language codes match Tuxphone: de, en, fr, it, es, nl, pt, ja.
Portuguese uses the existing Brazilian Portuguese README and screenshot;
the public route is /pt/. Edit the corresponding root README for introductory copy and status;
`locales.json` contains navigation, feature and image labels. The
build renders the full technical README sections with Pandoc and copies
original repository images without resampling.

Local preview (Python 3, Pandoc and a browser):

```sh
python3 website/build.py
python3 -m http.server --directory _site 8000
```

Open http://localhost:8000/ or a direct language path. To test the generated
site using Chromium, install Playwright and its browser, then run:

```sh
python3 -m pip install playwright
python3 -m playwright install chromium
python3 website/check.py
```

Set CHROMIUM_PATH to an installed Chromium executable if needed.

The GitHub Actions workflow tests pull requests without publishing. On main,
it deploys the tested artifact if GitHub Pages is configured to use GitHub
Actions. No ISO build or release is started by this website workflow.

The gallery reads its image paths, localized captions and QEMU run link directly
from each current README. The original screenshots are copied without resampling.
When refreshing screenshots, update the README links and the localized evidence
caption together. Never use mockups as test evidence. The monitor icon is copied
from the existing 256x256 Hicolor asset without modification.

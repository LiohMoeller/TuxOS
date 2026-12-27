"""Negative controls: deliberately broken site or release must fail closed."""
from copy import deepcopy
import hashlib
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase, main

from build import ISO, SUMS, BASE, OUT, LOCALES
from check_static import check_page, check_locales
from check_live import snapshot, match, verify
from verify_release import verify_release
from release import REPO


class SiteRegression(TestCase):
    def test_localized_page_failures(self):
        page = OUT / "de" / "index.html"
        original = page.read_bytes()
        text = original.decode()
        mutations = [
            ('href="' + ISO + '"', 'href="https://example.invalid/stale.iso"'),
            ('href="' + SUMS + '"', 'href="https://example.invalid/SHA256SUMS"'),
            ('aria-labelledby="tuxnews-title"', 'aria-labelledby="missing-heading"'),
            ('id="install-warning"', 'id="missing-install-warning"'),
            ('href="' + BASE + 'de/"', 'href="https://example.invalid/de/"'),
            ('alt="' + LOCALES["de"]["programmes_apps"][0]["alt"] + '"', 'alt=""'),
            ('href="https://www.patreon.com/tuxnews"', 'href="https://example.invalid/patreon"'),
        ]
        try:
            for old, new in mutations:
                with self.subTest(mutation=old):
                    self.assertIn(old, text)
                    page.write_text(text.replace(old, new, 1))
                    with self.assertRaises(AssertionError):
                        check_page("de", page)
        finally:
            page.write_bytes(original)
        check_page("de", page)

    def test_locale_missing_or_untranslated(self):
        for mutate in (
            lambda data: data.pop("ja"),
            lambda data: data["fr"].pop("support"),
            lambda data: data["de"].update(patreon_description=data["en"]["patreon_description"]),
            lambda data: data["pt"]["programmes_apps"][0].update(alt=""),
        ):
            data = deepcopy(LOCALES)
            mutate(data)
            with self.assertRaises(AssertionError):
                check_locales(data)
        check_locales(LOCALES)

    def test_live_parity_rejects_wrong_bytes_and_missing_locale(self):
        expected = snapshot(OUT)
        self.assertTrue(match((OUT / "en/index.html").read_bytes(), expected["en/index.html"]))
        self.assertFalse(match(b"broken public page", expected["en/index.html"]))
        with self.assertRaises(ValueError):
            verify({k: v for k, v in expected.items() if k != "ja/index.html"}, "test",
                   check=lambda *args: None, pause=lambda _: None)
        attempts = []
        def wrong(path, *_):
            if path == "de/index.html":
                attempts.append(path)
                return "wrong bytes"
            return None
        with self.assertRaisesRegex(RuntimeError, "de/index.html"):
            verify(expected, "test", check=wrong, pause=lambda _: None)
        self.assertEqual(len(attempts), 5)


class SignedReleaseRegression(TestCase):
    def test_signed_manifest_guard(self):
        version = "20261227025024"
        name = "TuxOS-20261227-025024.iso"
        tag = f"iso-amd64-{version}"
        payload = hashlib.sha256(b"ISO fixture").hexdigest()
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Disposable test key only; no production signing material.
            key, cert = root / "key.pem", root / "test.pem"
            subprocess.run(["openssl", "req", "-new", "-x509", "-newkey", "rsa:2048", "-nodes",
                            "-days", "1", "-subj", "/CN=Fixture", "-keyout", str(key),
                            "-out", str(cert)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            der = subprocess.check_output(["openssl", "x509", "-outform", "DER"], input=cert.read_bytes())
            fingerprint = hashlib.sha256(der).hexdigest()
            manifest, sig = root / "SHA256SUMS", root / "SHA256SUMS.sig"

            def sign(text):
                manifest.write_text(text)
                subprocess.run(["openssl", "dgst", "-sha256", "-sign", str(key),
                                "-out", str(sig), str(manifest)], check=True)

            def asset(filename, content):
                return dict(name=filename, state="uploaded", size=len(content),
                            browser_download_url=f"{REPO}/releases/download/{tag}/{filename}",
                            digest="sha256:" + hashlib.sha256(content).hexdigest())

            def release():
                return dict(tag_name=tag, draft=False, prerelease=False, assets=[
                    asset(name, b"ISO fixture"),
                    *(asset(f.name, f.read_bytes()) for f in (manifest, sig, cert))])

            good = f"{payload}  {name}\n"
            sign(good)
            self.assertEqual(verify_release(release(), root, fingerprint), (version, name))
            with self.assertRaisesRegex(ValueError, "fingerprint mismatch"):
                verify_release(release(), root, "0" * 64)
            original = release()
            manifest.write_bytes(b"tampered manifest")
            with self.assertRaisesRegex(ValueError, "does not match GitHub metadata"):
                verify_release(original, root, fingerprint)
            # A forged manifest matching GitHub metadata but not the detached signature fails.
            with self.assertRaises(subprocess.CalledProcessError):
                verify_release(release(), root, fingerprint)
            for invalid in (good + good, f"{payload}  TuxOS-20261227025024.iso\n",
                            f"{'0' * 64}  {name}\n"):
                sign(invalid)
                with self.assertRaises(ValueError):
                    verify_release(release(), root, fingerprint)


if __name__ == "__main__":
    main()

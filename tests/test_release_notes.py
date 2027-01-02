"""Check the localized release notes for both ordinary signed release types."""
import pathlib
import runpy
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
notes = runpy.run_path(str(ROOT / "tools/release-notes"))["notes"]
TITLES = ["Deutsch", "English", "Français", "Italiano", "Español", "Nederlands", "Português (Brasil)", "日本語"]


class ReleaseNotesTests(unittest.TestCase):
    def test_locales_and_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            image = pathlib.Path(tmp) / "TuxOS-20261229-123456.iso"
            image.write_bytes(b"release test image")
            for tag, sums in (("iso-amd64-20261229123456", "SHA256SUMS"), ("ota-amd64-bls-v1", "ISO-SHA256SUMS")):
                body = notes(image, tag, "a" * 40, "123456")
                positions = [body.index("## " + title + "\n") for title in TITLES]
                self.assertEqual(positions, sorted(positions))
                url = "https://github.com/LiohMoeller/TuxOS/releases/download/" + tag
                for start, end in zip(positions, positions[1:] + [len(body)]):
                    part = body[start:end]
                    self.assertIn(url + "/" + image.name, part)
                    self.assertIn(url + "/" + sums, part)
                    self.assertIn("Tuxupdate", part)
                    self.assertIn("Debian", part)
                    self.assertIn("IPP", part)
                    self.assertIn("Intel", part)
                    self.assertIn("Hauppauge", part)
                    for feature in ("WireGuard", "OpenConnect", "OpenVPN", "SSH", "docs/ssh.md"):
                        self.assertIn(feature, part)
                self.assertIn("SHA-256", body)
                self.assertIn("https://github.com/LiohMoeller/TuxOS/actions/runs/123456", body)


if __name__ == "__main__":
    unittest.main()

"""Protect direct download links to both historic and future ISO assets."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase, main

from release import REPO, select_release

VERSION = "20261227025024"
OLD = "TuxOS-20261227025024.iso"
NEW = "TuxOS-20261227-025024.iso"
TAG = "iso-amd64-" + VERSION


def fixture(iso):
    return dict(tag_name=TAG, draft=False, prerelease=False, assets=[
        dict(name=name, state="uploaded", size=123,
             browser_download_url=f"{REPO}/releases/download/{TAG}/{name}")
        for name in (iso, "SHA256SUMS")])


class Release(TestCase):
    def test_legacy_and_new_download_names(self):
        for name in (OLD, NEW):
            with self.subTest(name=name):
                release = fixture(name)
                self.assertEqual(select_release(release), (VERSION, name))
                with TemporaryDirectory() as tmp:
                    metadata = Path(tmp)/"release.json"
                    metadata.write_text(json.dumps(release))
                    result = subprocess.check_output(
                        [sys.executable, str(Path(__file__).with_name("release.py")), str(metadata)],
                        text=True)
                self.assertEqual(result.splitlines(),
                                 [f"TUXOS_ISO_VERSION={VERSION}", f"TUXOS_ISO_ASSET={name}"])

    def test_reject_unpublished_mismatched_or_ambiguous_assets(self):
        original = fixture(NEW)
        for mutate in (
            lambda r: r.update(draft=True),
            lambda r: r.update(prerelease=True),
            lambda r: r.update(tag_name="ota-amd64-bls-v1"),
            lambda r: r["assets"].pop(),
            lambda r: r["assets"][0].update(state="starter"),
            lambda r: r["assets"][0].update(size=0),
            lambda r: r["assets"][0].update(browser_download_url="https://example.com/file"),
            lambda r: r["assets"][1].update(browser_download_url=f"{REPO}/releases/download/iso-amd64-20261227025025/SHA256SUMS"),
            lambda r: r["assets"].append(fixture(OLD)["assets"][0]),
            lambda r: r["assets"][0].update(name="TuxOS-20261227-025025.iso"),
        ):
            release = deepcopy(original)
            mutate(release)
            with self.assertRaises(ValueError):
                select_release(release)


if __name__ == "__main__":
    main()

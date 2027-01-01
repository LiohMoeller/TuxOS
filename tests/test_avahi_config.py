"""Exercise the actual installed tmpfiles rule against isolated /etc trees."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class AvahiConfigTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.config = self.root / "etc/avahi/avahi-daemon.conf"
        self.vendor = self.root / "usr/share/tuxos/avahi-daemon.conf"
        self.vendor.parent.mkdir(parents=True)
        self.vendor.write_bytes(b"[server]\nuse-ipv4=yes\n")
        self.vendor.chmod(0o644)
        (self.root / "etc").mkdir()
        rules = self.root / "usr/lib/tmpfiles.d"
        rules.mkdir(parents=True)
        shutil.copyfile(ROOT / "config/tuxos-avahi.conf", rules / "tuxos-avahi.conf")

    def repair(self):
        subprocess.run(["systemd-tmpfiles", "--root=" + str(self.root),
                        "--create", "tuxos-avahi.conf"], check=True)

    def test_missing_directory_and_file(self):
        self.repair()
        self.assertEqual(self.config.read_bytes(), self.vendor.read_bytes())
        self.assertEqual(self.config.stat().st_mode & 0o777, 0o644)
        self.assertEqual(self.config.stat().st_uid, self.vendor.stat().st_uid)
        self.config.unlink()
        self.repair()
        self.assertEqual(self.config.read_bytes(), self.vendor.read_bytes())

    def test_custom_including_empty_is_preserved(self):
        self.config.parent.mkdir()
        for data in (b"# custom\n", b""):
            with self.subTest(data=data):
                self.config.write_bytes(data)
                self.config.chmod(0o600)
                before = self.config.stat()
                self.repair()
                self.assertEqual(self.config.read_bytes(), data)
                self.assertEqual(self.config.stat().st_mode, before.st_mode)
                self.assertEqual(self.config.stat().st_ino, before.st_ino)

    def test_existing_symlink_untouched(self):
        self.config.parent.mkdir()
        target = self.root / "etc/custom-avahi"
        target.write_bytes(b"custom")
        self.config.symlink_to("../custom-avahi")
        self.repair()
        self.assertTrue(self.config.is_symlink())
        self.assertEqual(os.readlink(self.config), "../custom-avahi")
        self.assertEqual(target.read_bytes(), b"custom")

    def test_signed_source_and_native_gates(self):
        config = (ROOT / "config/desktop").read_text()
        self.assertIn("md5sum -c -", config)
        self.assertIn("install -Dm644 /etc/avahi/avahi-daemon.conf /usr/share/tuxos/avahi-daemon.conf", config)
        self.assertIn('config/tuxos-avahi.conf "$root/usr/lib/tmpfiles.d/tuxos-avahi.conf"', (ROOT / "scripts/configure").read_text())
        self.assertIn("avahi-daemon", (ROOT / "mkosi.conf").read_text().split("Packages=\n",1)[1].split())
        for marker in ("AVAHI_MISSING_STAGED", "AVAHI_OTA_REPAIRED", "AVAHI_DISCOVERY", "AVAHI_CUSTOM_PRESERVED"):
            self.assertIn("QA_PERIPHERAL_" + marker, (ROOT / "tests/update").read_text())
            self.assertIn('wait_for("PERIPHERAL_' + marker + '"', (ROOT / "tests/boot.py").read_text())


if __name__ == "__main__":
    unittest.main()

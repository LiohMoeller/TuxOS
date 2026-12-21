"""Check the boot payload and the real transfer definitions together."""
import configparser
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class BootSlots(unittest.TestCase):
    def test_transfer_set(self):
        targets = []
        for path in sorted((ROOT / "ota").glob("*.transfer")):
            config = configparser.ConfigParser(interpolation=None)
            config.read(path)
            self.assertEqual(config["Transfer"]["ProtectVersion"], "%A")
            self.assertTrue(config["Transfer"].getboolean("Verify"))
            targets.append(config["Source"]["MatchPattern"])
            if config["Target"]["Type"] == "regular-file":
                self.assertEqual(config["Target"]["InstancesMax"], "2")
                self.assertEqual(config["Target"]["PathRelativeTo"], "boot")
        self.assertEqual(targets, ["tuxos_@v." + suffix for suffix in
                                  ("usr.raw", "verity.raw", "linux", "initrd", "conf")])
        self.assertEqual(config["Target"]["TriesLeft"], "3")
        self.assertEqual(config["Target"]["Path"], "/loader/entries")
        self.assertEqual(config["Target"]["MatchPattern"].split(),
                         ["tuxos_@v+@l-@d.conf", "tuxos_@v+@l.conf", "tuxos_@v.conf"])

    def test_two_boot_payloads(self):
        script = (ROOT / "scripts/pack").read_text()
        function = script[script.index("slot_files() {"):script.index("make_iso() {")]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for i in (1, 2):
                version = str(20261221000000 + i)
                digest = str(i) * 64
                prefix = "tuxos_" + version
                (root / "kernel").write_text(version)
                (root / "ram").write_text(digest)
                subprocess.run(["bash", "-euc", function + """
kernel=kernel
initrd=ram
installed_options=splash
slot_files "$1" "$2" "$3"
""", "test", prefix, version, digest], cwd=root, check=True)
                entry = (root / (prefix + ".conf")).read_text().splitlines()
                self.assertIn(f"linux /EFI/TuxOS/{prefix}.linux", entry)
                self.assertIn(f"initrd /EFI/TuxOS/{prefix}.initrd", entry)
                self.assertIn(f"tuxos.slot={version} tuxos.hash={digest}", entry[-1])
            self.assertEqual((root / "tuxos_20261221000001.linux").read_text(), "20261221000001")
            self.assertEqual((root / "tuxos_20261221000001.initrd").read_text(), "1" * 64)

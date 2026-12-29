"""Exercise the hardware manifest audit without touching host package state."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("hardware_support", ROOT / "tools/check-hardware-support.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class HardwareSupportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.manifest = self.root / "packages.tsv"
        self.manifest.write_text("".join(f"{name}\t1\n" for name in audit.REQUIRED))
        for path in audit.EXECUTABLES:
            p = self.root / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"driver")
            p.chmod(0o755)
        info = self.root / "var/lib/dpkg/info"
        info.mkdir(parents=True)
        for name in audit.NEW_FIRMWARE:
            p = self.root / "usr/lib/firmware" / (name + ".bin")
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"firmware")
            (info / (name + ".list")).write_text("/" + str(p.relative_to(self.root)) + "\n")

    def test_complete_package_payloads(self):
        audit.check(self.manifest, self.root)

    def test_individual_license_packages_must_not_be_bundled(self):
        original = self.manifest.read_text()
        for name in audit.EXCLUDED_EULA:
            with self.subTest(package=name):
                self.manifest.write_text(original + name + "\t1\n")
                with self.assertRaisesRegex(ValueError, name):
                    audit.check(self.manifest, self.root)

    def test_missing_package_fails(self):
        self.manifest.write_text(self.manifest.read_text().replace("printer-driver-brlaser\t1\n", ""))
        with self.assertRaisesRegex(ValueError, "printer-driver-brlaser"):
            audit.check(self.manifest, self.root)

    def test_missing_or_non_executable_filter_fails(self):
        p = self.root / "usr/lib/cups/filter/rastertobrlaser"
        p.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "rastertobrlaser"):
            audit.check(self.manifest, self.root)
        p.unlink()
        with self.assertRaisesRegex(ValueError, "rastertobrlaser"):
            audit.check(self.manifest, self.root)

    def test_missing_firmware_payload_fails(self):
        (self.root / "usr/lib/firmware/firmware-intel-misc.bin").unlink()
        with self.assertRaisesRegex(ValueError, "firmware-intel-misc"):
            audit.check(self.manifest, self.root)

    def test_build_and_native_gates_use_audit(self):
        config = (ROOT / "mkosi.conf").read_text().split("Packages=\n", 1)[1].split()
        self.assertTrue(set(audit.NEW_FIRMWARE) <= set(config))
        self.assertFalse(audit.EXCLUDED_EULA & set(config))
        self.assertIn("printer-driver-all-enforce", config)
        self.assertIn("WithRecommends=no", (ROOT / "mkosi.conf").read_text())
        self.assertIn("tools/check-hardware-support.py dist/packages.tsv", (ROOT / "scripts/pack").read_text())
        self.assertIn("tools/check-iso-size", (ROOT / "scripts/pack").read_text())
        self.assertIn("QA_PERIPHERAL_DRIVER_CATALOG", (ROOT / "tests/update").read_text())
        self.assertIn('wait_for("PERIPHERAL_DRIVER_CATALOG",150)', (ROOT / "tests/boot.py").read_text())


if __name__ == "__main__":
    unittest.main()

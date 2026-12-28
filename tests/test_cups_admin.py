import importlib.util
import os
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("cups_admin", Path(__file__).resolve().parents[1] / "config/cups-admin.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class CupsAdminTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        root = Path(self.directory.name)
        self.config = root / "cups-files.conf"
        self.vendor = root / "vendor"
        self.original = b"# Debian default\n" + module.OLD + b"User lp\n"
        self.vendor.write_bytes(self.original)
        self.config.write_bytes(self.original)
        self.config.chmod(0o640)

    def migrate(self, required=False):
        return module.migrate(self.config, self.vendor, uid=os.getuid(), required=required)

    def test_default_only_and_idempotent(self):
        self.assertTrue(self.migrate(required=True))
        self.assertEqual(self.config.read_bytes(), self.original.replace(module.OLD,module.NEW))
        self.assertEqual(self.config.stat().st_mode & 0o777, 0o640)
        self.assertFalse(self.migrate())

    def test_custom_unchanged(self):
        custom = self.original + b"# Administrator local setting\n"
        self.config.write_bytes(custom)
        self.assertFalse(self.migrate())
        self.assertEqual(self.config.read_bytes(), custom)

    def test_reject_symlink_and_group_writable(self):
        self.config.unlink()
        self.config.symlink_to(self.vendor)
        self.assertFalse(self.migrate())
        self.assertEqual(self.vendor.read_bytes(), self.original)
        self.config.unlink()
        self.config.write_bytes(self.original)
        self.config.chmod(0o666)
        self.assertFalse(self.migrate())
        self.assertEqual(self.config.read_bytes(), self.original)

    def test_build_fails_if_vendor_changes(self):
        self.config.write_bytes(b"# Unexpected local config\n")
        with self.assertRaises(ValueError):
            self.migrate(required=True)
        self.assertEqual(self.config.read_bytes(), b"# Unexpected local config\n")

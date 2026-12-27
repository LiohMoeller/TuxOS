import contextlib
import importlib.util
import io
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location("package_audit",Path(__file__).resolve().parents[1]/"scripts/audit-packages.py")
audit=importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)

class PackageAudit(unittest.TestCase):
    def run_audit(self,version):
        rows=["installed systemd 263-1 amd64 systemd 263-1",
              f"installed plasma-login-manager {version} amd64 plasma-login-manager {version}"]
        with contextlib.redirect_stdout(io.StringIO()) as out:
            audit.audit(["systemd 263-1 amd64","plasma-login-manager 6.7.4-3 amd64"],
                 rows,["plasma-login-manager=6.7.4-3+tuxos2"])
        return out.getvalue()

    def test_exact_backport(self):
        self.assertIn("exception",self.run_audit("6.7.4-3+tuxos2"))

    def test_unreviewed_version_rejected(self):
        with self.assertRaises(SystemExit):
            self.run_audit("6.7.4-3+tuxos3")

    def test_official_debian_package(self):
        self.assertNotIn("exception",self.run_audit("6.7.4-3"))

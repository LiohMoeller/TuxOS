import importlib.util
from pathlib import Path
import tempfile
from unittest import TestCase, mock

spec = importlib.util.spec_from_file_location("ldconfig_initial", "config/ldconfig-initial.py")
cache = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cache)


class InitialCache(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root, self.base = (Path(tmp.name) / name for name in ("root", "base"))
        for tree in (self.root, self.base):
            (tree / "etc/ld.so.conf.d").mkdir(parents=True)
            for name in ("ld.so.cache", "ld.so.conf", "ld.so.conf.d/libc.conf"):
                (tree / "etc" / name).write_bytes(name.encode())
            (tree / "lib").symlink_to("usr/lib")
            (tree / "lib64").symlink_to("usr/lib64")

    def test_exact_config_and_cache(self):
        self.assertTrue(cache.cache_matches(self.root, self.base))

    def test_added_config(self):
        (self.root / "etc/ld.so.conf.d/local.conf").touch()
        self.assertFalse(cache.cache_matches(self.root, self.base))

    def test_modified_cache(self):
        (self.root / "etc/ld.so.cache").write_bytes(b"changed")
        self.assertFalse(cache.cache_matches(self.root, self.base))

    def test_changed_library_alias(self):
        (self.root / "lib").unlink()
        (self.root / "lib").symlink_to("opt/lib")
        self.assertFalse(cache.cache_matches(self.root, self.base))

    def test_no_marker(self):
        self.assertFalse(cache.consume(self.root, "a" * 64))

    def test_marker_is_consumed_even_if_image_changed(self):
        marker = self.root / "etc/tuxos-ldconfig-initial"
        marker.write_text("a" * 64)
        marker.chmod(0o600)
        self.assertFalse(cache.consume(self.root, "b" * 64))
        self.assertFalse(marker.exists())

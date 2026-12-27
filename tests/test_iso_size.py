"""Exercise the same size check run by the builders and publishers."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase


class IsoSizeTests(TestCase):
    def test_exact_decimal_limit(self):
        with TemporaryDirectory() as root:
            image = Path(root) / "TuxOS.iso"
            # Sparse files make exact byte boundary checks cheap.
            for size, allowed in [(0, False), (1, True), (1999999999, True),
                                  (2000000000, False), (2147483647, False)]:
                with self.subTest(size=size), image.open("wb") as stream:
                    stream.truncate(size)
                    result = subprocess.run(["tools/check-iso-size", str(image)],
                                            capture_output=True, text=True)
                    self.assertEqual(result.returncode == 0, allowed)
                    self.assertIn(str(size), result.stdout + result.stderr)

    def test_missing_image_is_rejected(self):
        with TemporaryDirectory() as root:
            self.assertNotEqual(subprocess.run(["tools/check-iso-size", root + "/missing.iso"]).returncode, 0)

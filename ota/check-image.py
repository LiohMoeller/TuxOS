"""Bind each signed OTA resource to the corresponding file inside the verified ISO."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def compare(media, update, version):
    if not re.fullmatch(r"[0-9]{14}", version):
        raise ValueError("Invalid version")
    images = {
        "usr.raw": "live/filesystem.squashfs",
        "verity.raw": "live/filesystem.squashfs.verity",
        "linux": "tuxos.linux", "initrd": "tuxos.initrd", "conf": "tuxos.conf",
    }
    def parse(text):
        result = {}
        for line in text.splitlines():
            checksum, name = line.split("  ", 1)
            if not re.fullmatch("[0-9a-f]{64}", checksum) or name in result:
                raise ValueError("Malformed or duplicate checksum")
            result[name] = checksum
        return result
    iso_files = parse(media)
    ota_files = parse(update)
    expected = {f"tuxos_{version}.{suffix}": iso_files[name] for suffix, name in images.items()}
    if ota_files != expected:
        raise ValueError("ISO and OTA content differ")


if __name__ == "__main__":
    iso, manifest, version = sys.argv[1:]
    with tempfile.TemporaryDirectory() as work:
        inner = Path(work)/"SHA256SUMS"
        subprocess.run(["xorriso", "-osirrox", "on", "-indev", iso,
                        "-extract", "/SHA256SUMS", str(inner)], check=True)
        compare(inner.read_text("ascii"), Path(manifest).read_text("ascii"), version)

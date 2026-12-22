"""Check a fresh installation's exact loader cache; otherwise run ldconfig."""
import os
import re
import stat
import subprocess
from pathlib import Path


def consume(root, image_hash):
    marker = root / "etc/tuxos-ldconfig-initial"
    # A failed validation must not be retried after a later OTA or rollback.
    if not marker.is_file() or marker.is_symlink():
        return False
    info = marker.stat()
    expected = marker.read_text().strip()
    marker.unlink()
    return (info.st_uid == 0 and stat.S_IMODE(info.st_mode) == 0o600
            and re.fullmatch(r"[0-9a-f]{64}", image_hash) is not None
            and expected == image_hash)


def cache_matches(root, base):
    # Reject changed include files or added snippets, not just changed hashes.
    paths = ["etc/ld.so.cache", "etc/ld.so.conf"]
    for tree in (root, base):
        folder = tree / "etc/ld.so.conf.d"
        if folder.is_symlink() or not folder.is_dir():
            return False
    local = sorted(p.name for p in (root / "etc/ld.so.conf.d").glob("*.conf"))
    stock = sorted(p.name for p in (base / "etc/ld.so.conf.d").glob("*.conf"))
    if local != stock:
        return False
    paths += ["etc/ld.so.conf.d/" + name for name in stock]
    for name in paths:
        candidate, original = root / name, base / name
        if (candidate.is_symlink() or original.is_symlink()
                or not candidate.is_file() or not original.is_file()
                or candidate.read_bytes() != original.read_bytes()):
            return False
    # The cache is valid only for the original merged-/usr library paths.
    for name in ("lib", "lib64"):
        original, candidate = base / name, root / name
        if not original.is_symlink() or not candidate.is_symlink():
            return False
        if os.readlink(original) != os.readlink(candidate):
            return False
    return True


def verified_mounts():
    device = Path("/dev/mapper/tuxos-usr").stat().st_rdev
    for path in (Path("/usr"), Path("/run/tuxos-base")):
        if not path.is_mount() or path.stat().st_dev != device:
            return False
        if not os.statvfs(path).f_flag & os.ST_RDONLY:
            return False
        # No overlay or bind-mounted subtree may alter the library search paths.
        targets = subprocess.check_output(
            ["findmnt", "-rnR", "-M", str(path), "-o", "TARGET"], text=True)
        if targets.splitlines() != [str(path)]:
            return False
    return True


def main():
    try:
        hashes = [arg.split("=", 1)[1] for arg in Path("/proc/cmdline").read_text().split()
                  if arg.startswith("tuxos.hash=")]
        if len(hashes) != 1 or not consume(Path("/"), hashes[0]):
            return 1
        if not verified_mounts() or not cache_matches(Path("/"), Path("/run/tuxos-base")):
            return 1
    except (OSError, ValueError, subprocess.SubprocessError):
        return 1
    print("TUXOS_LDCONFIG_INITIAL_CACHE_REUSED", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

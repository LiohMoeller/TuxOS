"""Keep CUPS administrator authorization aligned with the existing sudo role.

Only migrate a byte-identical Debian vendor configuration. Never replace a
customised CUPS configuration, alter a password, or bypass CUPS/PAM checks.
"""
import argparse
import hashlib
import os
from pathlib import Path
import stat
import tempfile

CONFIG = Path("/etc/cups/cups-files.conf")
VENDOR = Path("/usr/share/cups/cups-files.conf.default")
MARKER = Path("/var/lib/tuxos/cups-admin-v1")
# Published TuxOS 20261227194836, Debian cups-daemon 2.4.21-2.
HISTORICAL = {"55e1f8f9615de13a77f25c5b13aa9924695724d8d1390d9658e0286964004406"}
OLD = b"SystemGroup root lpadmin\n"
NEW = b"SystemGroup root lpadmin sudo\n"


def replacement(data, vendor):
    if data != vendor and hashlib.sha256(data).hexdigest() not in HISTORICAL:
        return None
    if data.count(OLD) != 1:
        raise ValueError("Debian CUPS SystemGroup default not recognised")
    return data.replace(OLD, NEW, 1)


def migrate(config=CONFIG, vendor=VENDOR, uid=0, required=False):
    try:
        parent = config.parent.lstat()
        if not stat.S_ISDIR(parent.st_mode) or parent.st_uid != uid or parent.st_mode & 0o022:
            raise ValueError("Unsafe CUPS configuration directory")
        fd = os.open(config, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        with os.fdopen(fd, "rb") as stream:
            before = os.fstat(stream.fileno())
            if (not stat.S_ISREG(before.st_mode) or before.st_uid != uid or
                    before.st_nlink != 1 or before.st_mode & 0o022 or before.st_size > 65536):
                raise ValueError("Unsafe CUPS configuration file")
            original = stream.read()
        updated = replacement(original, vendor.read_bytes())
        if updated is None:
            if required:
                raise ValueError("New image lacks the exact Debian CUPS default")
            return False
        temp_fd, temp_name = tempfile.mkstemp(prefix=".tuxos-cups-files-", dir=config.parent)
        try:
            with os.fdopen(temp_fd, "wb") as stream:
                if uid == 0:
                    os.fchown(stream.fileno(), before.st_uid, before.st_gid)
                os.fchmod(stream.fileno(), stat.S_IMODE(before.st_mode))
                stream.write(updated)
                stream.flush()
                os.fsync(stream.fileno())
            now = config.lstat()
            if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (
                    now.st_dev, now.st_ino, now.st_size, now.st_mtime_ns):
                raise ValueError("CUPS configuration changed during migration")
            os.replace(temp_name, config)
            dir_fd = os.open(config.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        finally:
            Path(temp_name).unlink(missing_ok=True)
        return True
    except (OSError, ValueError) as error:
        if required:
            raise
        print("TuxOS CUPS admin configuration unchanged:", type(error).__name__, flush=True)
        return None  # failure: do not mark migration complete


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--image-build", action="store_true")
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    if args.once and MARKER.exists():
        raise SystemExit(0)
    changed = migrate(required=args.image_build)
    if changed:
        print("TuxOS: CUPS SystemGroup aligned with the installed administrator role.", flush=True)
    if (args.once or args.image_build) and changed is not None:
        # Fresh installations already have the correct configuration; old
        # systems receive one conditional migration. Custom configuration is
        # deliberately preserved. I/O/unsafe failures never record completion.
        MARKER.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix=".cups-admin-v1-", dir=MARKER.parent)
        try:
            with os.fdopen(fd, "w", encoding="ascii") as marker:
                marker.write("changed\n" if changed else "custom-preserved\n")
                marker.flush()
                os.fsync(marker.fileno())
            os.replace(temporary, MARKER)
            dir_fd = os.open(MARKER.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        finally:
            Path(temporary).unlink(missing_ok=True)

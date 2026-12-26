#!/usr/bin/python3 -I
"""Presentation hints for this installed TuxOS, not block-device access control."""
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

SYS = Path("/sys/class/block")
BYDEV = Path("/sys/dev/block")
USERNAME = re.compile(r"[a-z_][a-z0-9_-]{0,30}")
ROLES = {
    1: r"TUXOS_ESP", 2: r"(?:tuxos-\d{14}|_empty)",
    3: r"(?:verity-\d{14}|_empty)", 4: r"(?:tuxos-\d{14}|_empty)",
    5: r"(?:verity-\d{14}|_empty)", 6: r"TUXOS_ROOT", 7: r"TUXOS_HOME",
}


def mounted_device(path):
    device = Path(path).stat().st_dev
    return (BYDEV / f"{os.major(device)}:{os.minor(device)}").resolve(strict=True)


def role(part):
    number = int((part / "partition").read_text())
    words = dict(line.split("=", 1) for line in (part / "uevent").read_text().splitlines() if "=" in line)
    return number if re.fullmatch(ROLES.get(number, r"(?!)"), words.get("PARTNAME", "")) else 0


def owned_devices():
    # The three mounted filesystems must identify one exact installed disk.
    # Never infer system ownership from a label, removable bit or bus alone.
    root, home, esp = (mounted_device(p) for p in ("/", "/home", "/efi"))
    disk = root.parent
    if home.parent != disk or esp.parent != disk or [role(p) for p in (root,home,esp)] != [6,7,1]:
        return set()
    mapping = mounted_device("/usr")
    if (mapping / "dm/name").read_text().strip() != "tuxos-usr":
        return set()
    slaves = [(p.resolve(strict=True)) for p in (mapping / "slaves").iterdir()]
    if len(slaves) != 2 or any(p.parent != disk or role(p) not in (2,3,4,5) for p in slaves):
        return set()
    return {p for p in disk.iterdir() if (p/"partition").is_file() and role(p)} | {mapping}


def home_loop_name(node):
    # A LUKS homed image can expose a loop or a partition of that loop.
    loop = node.parent if (node / "partition").is_file() else node
    if not re.fullmatch(r"loop\d+", loop.name):
        return None
    backing = Path((loop / "loop/backing_file").read_text().strip())
    name = backing.stem
    if backing != Path("/home") / (name + ".home") or not USERNAME.fullmatch(name):
        return None
    # Check metadata, never read the private identity or home contents.
    image = backing.lstat()
    identity = (Path("/var/lib/systemd/home") / (name + ".identity")).lstat()
    if not stat.S_ISREG(image.st_mode) or image.st_dev != Path("/home").stat().st_dev:
        return None
    if not stat.S_ISREG(identity.st_mode) or identity.st_uid != 0:
        return None
    return name


def is_homed(node):
    if re.fullmatch(r"loop\d+(?:p\d+)?", node.name):
        return home_loop_name(node) is not None
    if not re.fullmatch(r"dm-\d+", node.name):
        return False
    dm_name = (node/"dm/name").read_text().strip()
    if not dm_name.startswith("home-"):
        return False
    slaves = list((node/"slaves").iterdir())
    if len(slaves) != 1:
        return False
    name = home_loop_name(slaves[0].resolve(strict=True))
    return name is not None and dm_name == "home-" + name


def hint(name):
    if not re.fullmatch(r"[a-z0-9-]+", name):
        return False
    try:
        system = owned_devices()
        if not system:
            return False
        node = (SYS/name).resolve(strict=True)
        return node in system or is_homed(node)
    except (OSError, ValueError):
        return False


def refresh():
    # Early initramfs discovered the disks before the immutable /usr rules
    # were available. Refresh only this installed disk and its /usr mapping.
    try:
        paths = owned_devices()
    except (OSError, ValueError):
        return
    if paths:
        subprocess.run(["udevadm", "trigger", "--action=change", *map(str, sorted(paths))],
                       check=True, timeout=20)
        subprocess.run(["udevadm", "settle", "--timeout=20"], check=True, timeout=25)


if __name__ == "__main__":
    if sys.argv[1:] == ["--refresh"]:
        refresh()
    elif len(sys.argv) == 2:
        sys.exit(0 if hint(sys.argv[1]) else 1)
    else:
        sys.exit(1)

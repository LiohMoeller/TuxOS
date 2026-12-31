#!/usr/bin/python3 -I
"""Unprivileged, read-only observed device inventory. No package operations."""
import json
from pathlib import Path
import re
import subprocess

# Deliberately conservative subset of explicitly documented PCI IDs. Not a
# qualification list: these candidates cannot be installed by this prototype.
# https://wiki.debian.org/wl (PCI IDs and free driver first)
WL_IDS = {"4311", "4312", "4315", "4727", "4328", "4329", "432a", "432b", "432c", "432d", "0576", "4353", "4357",
          "4358", "4359", "4365", "4331", "43b1", "43a0", "4360"}
# Examples explicitly in NVIDIA's 550.163.01 supported-chips list; no vendor-wide
# assertion, no legacy branch inference. TuxOS qualification is still absent.
# https://download.nvidia.com/XFree86/Linux-x86_64/550.163.01/README/supportedchips.html
NVIDIA_IDS = {"1b80", "1b81", "1c03", "1e04", "2204", "2684"}
BUCKETS = ("printers", "graphics", "network", "virtual")


def read(path):
    try:
        return path.read_text(errors="replace")[:512].strip()
    except OSError:
        return ""


def children(path):
    try:
        return sorted(path.iterdir())
    except OSError:
        return []


def clean(value):
    return "".join(c if c.isprintable() else " " for c in value).strip()[:200]


def driver(path):
    link = path / "driver"
    if link.is_symlink():
        return clean(link.resolve().name)
    return ""


def command(args, timeout=2):
    try:
        p = subprocess.run(args, text=True, errors="replace", capture_output=True,
                           timeout=timeout, check=False,
                           env={"PATH": "/usr/sbin:/usr/bin", "LC_ALL": "C"})
        return p.returncode, p.stdout[:262144]
    except (OSError, subprocess.SubprocessError):
        return -1, ""


def properties(path, run=command):
    rc, output = run(["/usr/bin/udevadm", "info", "--query=property", "--path", str(path)])
    if rc:
        return {}
    return dict(line.split("=", 1) for line in output.splitlines() if "=" in line)


def describe(path, fallback, run=command):
    prop = properties(path, run)
    name = prop.get("ID_MODEL_FROM_DATABASE") or prop.get("ID_MODEL", "").replace("_", " ")
    vendor = prop.get("ID_VENDOR_FROM_DATABASE") or prop.get("ID_VENDOR", "").replace("_", " ")
    return clean(" ".join(x for x in (vendor, name) if x)) or fallback


def row(name, ident, bound="", alternative="", kind="hardware"):
    return dict(name=name, identifier=ident, driver=bound, alternative=alternative,
                kind=kind, status="bound" if bound else "detected")


def pci_inventory(sysfs, result, run, bare_metal):
    for path in children(sysfs / "bus/pci/devices")[:256]:
        klass = read(path / "class").lower()
        vendor = read(path / "vendor").lower().removeprefix("0x")
        device = read(path / "device").lower().removeprefix("0x")
        if not re.fullmatch(r"[0-9a-f]{4}", vendor) or not re.fullmatch(r"[0-9a-f]{4}", device):
            continue
        if klass.startswith("0x03"):
            bucket = "graphics"
        elif klass.startswith("0x02"):
            bucket = "network"
        else:
            continue
        ident = f"{vendor}:{device}"
        bound = driver(path)
        fallback = f"PCI {ident}"
        alternative = ""
        # No guessing host GPU from a VirtualBox guest. A PCI device present
        # in this OS can be named, but we never infer a physical host driver.
        if bucket == "graphics" and vendor == "10de" and device in NVIDIA_IDS and bare_metal and bound != "nvidia":
            alternative = "nvidia"
        if bucket == "network" and vendor == "14e4" and device in WL_IDS and klass.startswith("0x0280") and bound != "wl":
            alternative = "wl"
        result[bucket].append(row(describe(path, fallback, run), ident, bound, alternative))


def usb_inventory(sysfs, result, run):
    for path in children(sysfs / "bus/usb/devices")[:256]:
        # Actual interfaces, not composite parent USB class or camera guesses.
        if not (path / "bInterfaceClass").is_file():
            continue
        prop = properties(path, run)
        typ = read(path / "bInterfaceClass").lower()
        if typ == "07" or prop.get("libsane_matched") == "yes" or prop.get("ID_SANE") == "1":
            result["printers"].append(row(describe(path, f"USB {path.name}", run),
                                          clean(path.name), driver(path), kind="usb"))
        if typ == "e0" and read(path / "bInterfaceSubClass") == "01":
            result["network"].append(row(describe(path, f"USB {path.name}", run),
                                         clean(path.name), driver(path), kind="bluetooth"))


def queue_inventory(result, run):
    rc, output = run(["/usr/bin/lpstat", "-p"])
    if rc:
        return False
    for line in output.splitlines():
        match = re.match(r"^printer ([^\s]+)\s", line)
        if match:
            name = clean(match[1])
            result["printers"].append(dict(name=name, identifier="", driver="", alternative="",
                                            kind="queue", status="configured"))
    return True


def inventory(sysfs=Path("/sys"), proc=Path("/proc"), run=command):
    result = {key: [] for key in BUCKETS}
    rc, detected = run(["/usr/bin/systemd-detect-virt", "--vm"])
    vm = clean(detected.strip()) if rc == 0 and detected.strip() != "none" else ""
    pci_inventory(sysfs, result, run, rc == 1 and detected.strip() == "none")
    usb_inventory(sysfs, result, run)
    # A real guest identifier; never recommend guest drivers on host hardware.
    if vm == "oracle":
        module = "vboxguest" if (sysfs / "module/vboxguest").is_dir() else ""
        result["virtual"].append(row("VirtualBox", "", module, kind="guest"))
    elif vm:
        result["virtual"].append(row(vm, "", kind="guest"))
    queues_ok = queue_inventory(result, run)
    return dict(schema=1, live="boot=live" in read(proc/"cmdline").split(),
                categories=result, printer_scan_ok=queues_ok)


if __name__ == "__main__":
    print(json.dumps(inventory(), ensure_ascii=False))

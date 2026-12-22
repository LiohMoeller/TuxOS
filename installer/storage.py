"""Presentation helpers for the installer storage inventory.

These functions consume lsblk JSON only. They never perform device I/O or
choose an installation target.
"""
from __future__ import annotations


def _mounted(node: dict) -> bool:
    mounts = node.get("mountpoints") or []
    if node.get("mountpoint"):
        return True
    if any(point for point in mounts):
        return True
    return any(_mounted(child) for child in node.get("children") or [])


def _capacity(size: int) -> str:
    if size <= 0:
        return "Unknown size"
    gib = size / (1024 ** 3)
    if gib >= 100:
        return f"{gib:.0f} GiB"
    return f"{gib:.1f} GiB"


def _kind(transport: str | None, path: str) -> str:
    if transport == "nvme" or path.startswith("/dev/nvme"):
        return "NVMe"
    if transport in ("sata", "ata"):
        return "SATA"
    if transport == "virtio" or path.startswith("/dev/vd"):
        return "VirtIO"
    if transport == "sas":
        return "SAS"
    if transport == "mmc" or path.startswith("/dev/mmcblk"):
        return "eMMC"
    return transport.upper() if transport else "Block device"


def inventory_entry(disk: dict, identity: str) -> dict:
    """Return UI-safe, human-readable metadata for one already-vetted disk."""
    path = disk.get("path") or ""
    vendor = (disk.get("vendor") or "").strip()
    model = (disk.get("model") or "").strip()
    transport = disk.get("tran")
    size = int(disk.get("size") or 0)
    children = disk.get("children") or []
    partitions = []
    details = []
    for child in children:
        if child.get("type") != "part":
            continue
        parts = [child.get("path") or child.get("name") or "Partition"]
        if child.get("partlabel"):
            parts.append(str(child["partlabel"]))
        if child.get("fstype"):
            parts.append(str(child["fstype"]))
        if child.get("size"):
            parts.append(_capacity(int(child["size"])))
        details.append(dict(label=" · ".join(parts), mounted=_mounted(child)))
        if _mounted(child):
            parts.append("mounted")
        partitions.append(" · ".join(parts))

    mount_status = "In use" if _mounted(disk) else "Not mounted"
    identity_label = " ".join(value for value in (vendor, model) if value)
    if not identity_label:
        identity_label = disk.get("name") or path or "Unknown drive"
    kind = _kind(transport, path)
    label = f"{identity_label} · {kind} · {_capacity(size)}"
    base_label = label
    if partitions:
        label += " · " + str(len(partitions)) + " partition(s)"
    return {
        "id": identity,
        "baseLabel": base_label,
        "partitionDetails": details,
        "path": path,
        "label": label,
        "vendor": vendor or "Unknown manufacturer",
        "model": model or disk.get("name") or "Unknown model",
        "transport": kind,
        "size": size,
        "size_label": _capacity(size),
        "partitions": partitions,
        "mount_status": mount_status,
        "available": not _mounted(disk),
    }


def usb_mounts(disk):
    """Return mounted USB nodes for display only. Never widen install eligibility."""
    if disk.get("tran") != "usb":
        return {}
    nodes = [disk, *(disk.get("children") or [])]
    return {node["path"]: tuple(p for p in node["mountpoints"] if p)
            for node in nodes if any(node.get("mountpoints") or [])}


def desktop_mounts(mounts):
    """Only handle regular, single mounts made in the live desktop's media directories."""
    import re
    return bool(mounts) and all(
        re.fullmatch(r"/dev/sd[a-z]+[0-9]*", path) and len(points) == 1
        and re.fullmatch(r"/(?:run/)?media/live/[^/]+", points[0])
        and points[0].split("/")[-1] not in (".", "..")
        for path, points in mounts.items())

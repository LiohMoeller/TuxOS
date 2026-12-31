#!/usr/bin/python3
"""Signed fixed CUPS pre-start hook; never opens or decodes vendor archives.

Each CUPS activation runs this outside the service's optional extension
namespace, before systemd sets up the main process's fresh mount namespace.
Only the bounded separately sandboxed preparation service builds images.
"""
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys

RUNTIME = Path("/run/tuxos-printer-drivers")
OS_RELEASE = Path("/usr/lib/os-release")
ID = re.compile(r"[a-z][a-z0-9-]{0,47}\Z")
VERSION = re.compile(r"[0-9]{14}\Z")
RAW = re.compile(r"tuxos-[a-z][a-z0-9-]{0,47}\.raw\Z")
BUILD = re.compile(r"\.build-[A-Za-z0-9_-]{1,32}\Z")
MAX_BUILD_DIRS = 16
UNIT = "tuxos-printer-drivers-prepare.service"
MAX_PAYLOAD = 128 * 1024 * 1024

def root_directory(path):
    path.mkdir(mode=0o755, exist_ok=True)
    for candidate in (path, *path.parents):
        info = candidate.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise RuntimeError("Unsafe printer runtime directory")

def secure_file(path, maximum):
    info = path.lstat()
    return stat.S_ISREG(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022 and 0 < info.st_size <= maximum

def safe_leftover(path):
    info = path.lstat()
    return stat.S_ISDIR(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022

def clear(runtime):
    root_directory(runtime)
    leftovers = []
    for path in runtime.iterdir():
        if path.name == "status.json" or RAW.fullmatch(path.name):
            # Unlink only immediate fixed-pattern files; never follow links.
            path.unlink()
        elif BUILD.fullmatch(path.name):
            leftovers.append(path)
    # Only preparation's bounded temporary tree names below the fixed
    # root-owned runtime, and only after the builder is quiescent.
    if len(leftovers) > MAX_BUILD_DIRS or not shutil.rmtree.avoids_symlink_attacks:
        raise RuntimeError("Cannot safely clean printer preparation leftovers")
    for path in leftovers:
        if not safe_leftover(path):
            raise RuntimeError("Unsafe printer preparation leftover")
        shutil.rmtree(path)

def host_version(osrelease):
    lines = osrelease.read_text().splitlines()
    version = [x.split("=",1)[1] for x in lines if x.startswith("VERSION_ID=")]
    image = [x.split("=",1)[1] for x in lines if x.startswith("IMAGE_VERSION=")]
    if "ID=tuxos" not in lines or len(version) != 1 or version != image or not VERSION.fullmatch(version[0]):
        raise RuntimeError("Inconsistent signed host image version")
    return version[0]

def validate(runtime, ids, osrelease):
    status = runtime / "status.json"
    if not secure_file(status, 4096):
        raise RuntimeError("Invalid preparation status")
    metadata = json.loads(status.read_text())
    if not isinstance(metadata, dict):
        raise RuntimeError("Invalid preparation status shape")
    prepared = metadata.get("prepared")
    if (metadata.get("schema") != 1 or metadata.get("host") != host_version(osrelease)
        or not isinstance(prepared, list) or not all(isinstance(x,str) and x in ids for x in prepared)
        or len(set(prepared)) != len(prepared)):
        raise RuntimeError("Invalid qualified preparation result")
    images = {path.name for path in runtime.iterdir() if RAW.fullmatch(path.name)}
    expected = {"tuxos-"+key+".raw" for key in prepared}
    if images != expected or not all(secure_file(runtime / name, MAX_PAYLOAD) for name in expected):
        raise RuntimeError("Invalid prepared image set")

def systemctl(*args, timeout):
    return subprocess.run(["/usr/bin/systemctl", *args], check=True, timeout=timeout,
                          env={"PATH":"/usr/sbin:/usr/bin","LC_ALL":"C"},
                          text=True, capture_output=True).stdout

def quiesce():
    # A timed-out client does not cancel a systemd job. Wait for an explicit
    # stop and verify no builder is still active before clearing its output.
    try:
        systemctl("stop", UNIT, timeout=12)
    except subprocess.SubprocessError:
        pass
    if systemctl("show", UNIT, "--property=ActiveState", "--value", timeout=5).strip() not in ("inactive", "failed"):
        raise RuntimeError("Cannot establish that printer preparation has stopped")

def coordinate(ids, runtime=RUNTIME, osrelease=OS_RELEASE):
    if not ids or len(set(ids)) != len(ids) or not all(ID.fullmatch(key) for key in ids):
        raise RuntimeError("Unqualified printer runtime IDs")
    # Stop a prior/root-started builder before removing stale paths. Under
    # normal operation the oneshot is already inactive.
    quiesce()
    clear(runtime)
    try:
        systemctl("start", UNIT, timeout=50)
        # Type=oneshot without RemainAfterExit must be fully quiescent now.
        if systemctl("show", UNIT, "--property=ActiveState", "--value", timeout=5).strip() != "inactive":
            raise RuntimeError("Preparation did not complete")
        validate(runtime, ids, osrelease)
    except (OSError, ValueError, TypeError, RuntimeError, subprocess.SubprocessError) as error:
        # A bad archive, absent status, timeout or failure must not leave an
        # optional mount candidate. Ordinary CUPS can start without it.
        quiesce()
        clear(runtime)
        print(f"Optional printer preparation unavailable: {error}", file=sys.stderr)

if __name__ == "__main__":
    if os.geteuid() != 0:
        raise SystemExit("Administrator authorization required")
    coordinate(sys.argv[1:])

#!/usr/bin/python3
"""Local, administrator-authorized printer-only system extensions.

No vendor archive is downloaded or distributed by TuxOS. No package maintainer
script, driver, installer, or archive path from a user is executed as root.
Only exact qualified catalog artifacts can reach the staging and activation path.
"""
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import resource
import shutil
import stat
import struct
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
CATALOG = HERE / "catalog.json"
STATE = Path("/var/lib/tuxos/printer-drivers")
HOST = Path("/")
OS_RELEASE = Path("/usr/lib/os-release")
MAX_ARCHIVE = 32 * 1024 * 1024
MAX_PAYLOAD = 128 * 1024 * 1024
MAX_FILES = 10000
ID = re.compile(r"[a-z][a-z0-9-]{0,47}\Z")
SHA = re.compile(r"[a-f0-9]{64}\Z")
VERSION = re.compile(r"[0-9]{14}\Z")
MODE = (0o644, 0o755)
CUPS = "/usr/bin/systemctl"
DPKG_DEB = "/usr/bin/dpkg-deb"
RUNUSER = "/usr/sbin/runuser"
SQUASH = "/usr/bin/mksquashfs"

class DriverError(RuntimeError):
    pass

def digest(data):
    return hashlib.sha256(data).hexdigest()

def hash_file(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def canonical(name):
    # Debian archives conventionally prefix relative members with "./".
    if name.startswith("./"):
        name = name[2:]
    if not name or name == ".":
        return ""
    if name.startswith("/") or len(name) > 512 or "\\" in name or any(ord(c) < 32 for c in name):
        raise DriverError("Unsafe archive path")
    parts = name.rstrip("/").split("/")
    if any(p in ("", ".", "..") for p in parts):
        raise DriverError("Unsafe archive path")
    return "/".join(parts)

def vendor_destination(driver, name):
    """Hard boundary independent of the signed catalog's exact file list."""
    if driver == "canon-ij":
        permitted = (
            r"usr/lib/cups/filter/(?:cmdtocanonij[23]|rastertocanonij)",
            r"usr/lib/cups/backend/cnijbe2",
            r"usr/bin/(?:tocanonij|tocnpwg|cnijlgmon3)",
            r"usr/lib/(?:x86_64-linux-gnu/)?lib(?:cnnet|cnbp|cncl|cnij)[A-Za-z0-9_.-]*\.so(?:\.[0-9.]+)?",
            r"usr/lib/(?:x86_64-linux-gnu/)?bjlib2/[A-Za-z0-9_.-]+",
            r"usr/share/(?:cups/model|ppd/cnijfilter2)/canon[A-Za-z0-9_.-]+\.ppd(?:\.gz)?",
            r"usr/share/(?:cmdtocanonij[23]|cnijlgmon3)/[A-Za-z0-9_./-]+",
            r"usr/share/locale/[A-Za-z0-9_@.-]+/LC_MESSAGES/(?:cnijlgmon3|cmdtocanonij[23])\.mo",
            r"usr/share/doc/cnijfilter2/[A-Za-z0-9_./-]+",
        )
        return any(re.fullmatch(p, name) for p in permitted)
    # Future vendor adapters must add a narrow, reviewed boundary here. A
    # discovery-only catalog entry never authorizes arbitrary package paths.
    return False

def load_catalog(path=CATALOG):
    obj = json.loads(path.read_text(encoding="utf-8"))
    if obj["schema"] != 1:
        raise DriverError("Unsupported driver catalog")
    result = {}
    for driver in obj["drivers"]:
        key = driver["id"]
        if not ID.fullmatch(key) or key in result:
            raise DriverError("Invalid or duplicate catalog id")
        if driver["status"] not in ("discovery", "native", "qualified"):
            raise DriverError("Unknown catalog status")
        result[key] = driver
    return result

def qualified(driver):
    if driver["status"] != "qualified" or not driver.get("artifacts") or not driver.get("host_files_sha256"):
        raise DriverError("This driver is not yet qualified for installation")
    if not driver.get("qualification_evidence") or not driver.get("cups_model_tokens"):
        raise DriverError("Missing native qualification evidence")
    if not all(isinstance(token, str) and token and not any(ord(c)<32 for c in token)
               for token in driver["cups_model_tokens"]):
        raise DriverError("Invalid qualified CUPS model token")
    seen = {}
    for item in driver["artifacts"]:
        if not SHA.fullmatch(item["sha256"]) or not item["files"]:
            raise DriverError("Missing qualified package digest or file manifest")
        if item.get("archive_member") and canonical(item["archive_member"]) != item["archive_member"]:
            raise DriverError("Invalid package member")
        for src, specification in item["files"].items():
            dst = specification["to"]
            if (canonical(src) != src or canonical(dst) != dst
                    or not vendor_destination(driver["id"], dst) or dst in seen):
                raise DriverError("Invalid or overlapping vendor destination")
            if specification.get("type", "file") == "file":
                if specification["mode"] not in MODE or not SHA.fullmatch(specification["sha256"]):
                    raise DriverError("Invalid file mode or digest")
            elif specification["type"] == "symlink":
                target = specification["target"]
                if not target or target.startswith("/") or "\\" in target or any(ord(c)<32 for c in target):
                    raise DriverError("Invalid symlink target")
            else:
                raise DriverError("Unsupported file type")
            seen[dst] = specification
    for artifact in driver["artifacts"]:
        for spec in artifact["files"].values():
            if spec.get("type") == "symlink":
                target = posixpath.normpath(posixpath.join(posixpath.dirname(spec["to"]), spec["target"]))
                visited = {spec["to"]}
                while target in seen and seen[target].get("type") == "symlink":
                    if target in visited:
                        raise DriverError("Vendor symlink cycle")
                    visited.add(target)
                    target = posixpath.normpath(posixpath.join(posixpath.dirname(target), seen[target]["target"]))
                if target not in seen:
                    raise DriverError("Symlink target outside vendor payload")
    for path, sha in driver["host_files_sha256"].items():
        if canonical(path) != path or not path.startswith("usr/") or not SHA.fullmatch(sha):
            raise DriverError("Invalid ABI witness")
    return driver

def verify_abi(driver, host=HOST):
    qualified(driver)
    for path, sha in driver["host_files_sha256"].items():
        file = host / path
        if not file.is_file() or hash_file(file) != sha:
            raise DriverError("Driver incompatible with the running TuxOS image")

def host_version(osrelease=OS_RELEASE):
    lines = osrelease.read_text(encoding="utf-8").splitlines()
    if "ID=tuxos" not in lines:
        raise DriverError("TuxOS required")
    version = [x.removeprefix("VERSION_ID=") for x in lines if x.startswith("VERSION_ID=")]
    if len(version) != 1 or not VERSION.fullmatch(version[0]):
        raise DriverError("Unknown TuxOS image version")
    return version[0]

def read_exact(stream, count):
    chunks = bytearray()
    while len(chunks) < count:
        part = stream.read(min(count - len(chunks), 1024 * 1024))
        if not part:
            raise DriverError("Incomplete local driver file")
        chunks.extend(part)
    return bytes(chunks)

def read_artifacts(stream, driver):
    qualified(driver)
    for item in driver["artifacts"]:
        length = struct.unpack(">I", read_exact(stream, 4))[0]
        if not 0 < length <= MAX_ARCHIVE:
            raise DriverError("Driver archive exceeds the size limit")
        data = read_exact(stream, length)
        if digest(data) != item["sha256"]:
            raise DriverError("Driver file checksum does not match the qualified catalog")
        yield item, data
    if stream.read(1):
        raise DriverError("Unexpected additional archive data")

def archive_member(data, member):
    if not member:
        return data
    result = None
    import io
    count = 0
    total = 0
    with tarfile.open(fileobj=io.BytesIO(data), mode="r|*") as archive:
        seen = set()
        for entry in archive:
            count += 1
            total += entry.size
            if count > MAX_FILES or total > MAX_PAYLOAD:
                raise DriverError("Vendor archive exceeds bounds")
            name = canonical(entry.name)
            if name in seen:
                raise DriverError("Duplicate vendor archive path")
            seen.add(name)
            if name == member:
                if not entry.isfile() or not 0 < entry.size <= MAX_ARCHIVE:
                    raise DriverError("Expected a regular Debian package")
                result = read_exact(archive.extractfile(entry), entry.size)
    if result is None:
        raise DriverError("Expected Debian package not found")
    return result

def safe_target(root, destination, host):
    dest = root / destination
    for p in reversed(dest.parents):
        if p == root or root not in p.parents:
            continue
        if p.is_symlink() or (p.exists() and not p.is_dir()):
            raise DriverError("Unsafe staging directory")
    base = host / destination
    for p in base.parents:
        if p == host:
            break
        if p.is_symlink() or (p.exists() and not p.is_dir()):
            raise DriverError("Vendor path would traverse a host symlink")
    if os.path.lexists(base) or os.path.lexists(dest):
        raise DriverError("Vendor file would replace an existing file")
    dest.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
    return dest

def stage_payload(payload_stream, artifact, driver, root, host=HOST):
    seen, staged, ignored = set(), set(), set(artifact.get("ignore", []))
    total = 0
    count = 0
    with tarfile.open(fileobj=payload_stream, mode="r|") as archive:
        for entry in archive:
            count += 1
            total += entry.size
            if count > MAX_FILES or total > MAX_PAYLOAD:
                raise DriverError("Expanded package exceeds bounds")
            name = canonical(entry.name)
            if name in seen:
                raise DriverError("Duplicate package path")
            seen.add(name)
            if entry.isdir():
                continue
            spec = artifact["files"].get(name)
            if spec is None:
                if name in ignored and entry.isfile():
                    continue
                raise DriverError("Unknown package payload")
            if entry.mode & 0o7000:
                raise DriverError("Privileged mode in vendor package")
            destination = spec["to"]
            if not vendor_destination(driver["id"], destination):
                raise DriverError("Vendor file outside its destination boundary")
            dest = safe_target(root, destination, host)
            if spec.get("type", "file") == "file":
                if not entry.isfile() or entry.size > MAX_PAYLOAD:
                    raise DriverError("Expected a regular vendor file")
                data = read_exact(archive.extractfile(entry), entry.size)
                if digest(data) != spec["sha256"]:
                    raise DriverError("Vendor payload checksum mismatch")
                with dest.open("xb") as out:
                    out.write(data)
                dest.chmod(spec["mode"])
            else:
                if not entry.issym() or entry.linkname != spec["target"]:
                    raise DriverError("Unexpected vendor symlink")
                dest.symlink_to(entry.linkname)
            staged.add(name)
    if set(artifact["files"]) != staged:
        raise DriverError("Qualified package files missing")
    return len(staged)

def limited():
    resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_PAYLOAD, MAX_PAYLOAD))
    resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

def deb_payload(deb, artifact):
    # This private child receives the already pinned bytes; dpkg-deb does not
    # execute maintainer scripts. Decoding runs as nobody, not as root.
    with tempfile.TemporaryDirectory(prefix="tuxos-printer-deb-", dir="/tmp") as directory:
        work = Path(directory)
        work.chmod(0o711)
        package = work / "package.deb"
        package.write_bytes(deb)
        import grp
        os.chown(package, 0, grp.getgrnam('nogroup').gr_gid)
        package.chmod(0o640)
        cmd = [RUNUSER, "-u", "nobody", "--", DPKG_DEB]
        env = {"PATH": "/usr/sbin:/usr/bin", "LC_ALL": "C"}
        result = subprocess.run(cmd + ["--field", str(package), "Package", "Version", "Architecture"],
                                capture_output=True, text=True, timeout=30, check=True, env=env, preexec_fn=limited)
        fields = dict(x.split(": ", 1) for x in result.stdout.splitlines() if ": " in x)
        if fields != {"Package": artifact["package"], "Version": artifact["version"], "Architecture": artifact["architecture"]}:
            raise DriverError("Wrong Debian package identity")
        with tempfile.TemporaryFile() as output:
            subprocess.run(cmd + ["--fsys-tarfile", str(package)], stdout=output, stderr=subprocess.DEVNULL,
                           timeout=60, check=True, env=env, preexec_fn=limited)
            output.seek(0)
            yield output

def safe_state_directory(path, create=False, mode=0o755):
    if create:
        path.mkdir(mode=mode, exist_ok=True)
    # Do not traverse symlinks or directories writable by other users.
    for directory in (path, *path.parents):
        info = directory.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise DriverError("Unsafe printer extension directory")

def secure_file(path):
    info = path.lstat()
    return stat.S_ISREG(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022

def extension_name(driver):
    return "tuxos-" + driver["id"]

def compatible_images(catalog, version, state=STATE, host=HOST):
    paths = []
    try:
        safe_state_directory(state)
        safe_state_directory(state / version)
    except (OSError, DriverError):
        return paths
    for key, driver in catalog.items():
        try:
            verify_abi(driver, host)
            directory = state / version / key
            safe_state_directory(directory)
            marker = directory / "manifest.json"
            image = directory / (extension_name(driver) + ".raw")
            if not secure_file(marker) or not secure_file(image):
                continue
            if marker.stat().st_size > 4096 or not 0 < image.stat().st_size <= MAX_PAYLOAD:
                continue
            meta = json.loads(marker.read_text())
            if (meta["schema"] != 1 or meta["driver"] != key or meta["host"] != version
                    or meta["artifacts"] != [a["sha256"] for a in driver["artifacts"]]
                    or meta["image_sha256"] != hash_file(image)):
                continue
            paths.append(image)
        except (OSError, ValueError, KeyError, TypeError, DriverError):
            continue
    return paths

def generate(directory, catalog=CATALOG, state=STATE, host=HOST, osrelease=OS_RELEASE):
    version = host_version(osrelease)
    paths = compatible_images(load_catalog(catalog), version, state, host)
    if not paths:
        return
    target = directory / "cups.service.d" / "60-tuxos-printer-drivers.conf"
    target.parent.mkdir(parents=True, exist_ok=True)
    # The path is constructed exclusively from the root-owned state directory,
    # signed catalog IDs and numeric host version; no user text reaches unit syntax.
    target.write_text("[Service]\n" + "".join(f"ExtensionImages=-{p}:ro,nosuid,nodev\n" for p in paths))

def extension_metadata(root, driver, version):
    release = root / "usr/lib/extension-release.d" / ("extension-release." + extension_name(driver))
    release.parent.mkdir(parents=True, exist_ok=True)
    release.write_text(f"ID=tuxos\nVERSION_ID={version}\nARCHITECTURE=x86-64\n")
    release.chmod(0o644)

def run(cmd, **kwargs):
    return subprocess.run(cmd, check=True, timeout=90, env={"PATH": "/usr/sbin:/usr/bin", "LC_ALL": "C"}, **kwargs)

def cups_idle():
    result = run(["/usr/bin/lpstat", "-o"], capture_output=True, text=True)
    if result.stdout.strip():
        raise DriverError("Wait for all print jobs to finish")

def reconfigure():
    run([CUPS, "daemon-reload"])
    run([CUPS, "restart", "cups.service"])
    run([CUPS, "is-active", "--quiet", "cups.service"])

def verify_visible(driver):
    # CUPS queries the private extension's model list over the ordinary IPP
    # scheduler connection also used by KDE. Do not call an untrusted filter
    # outside that service or declare success merely because a file exists.
    models = run(["/usr/sbin/lpinfo", "-m"], capture_output=True, text=True).stdout
    if not all(token in models for token in driver["cups_model_tokens"]):
        raise DriverError("Installed driver models are unavailable in CUPS")

def publish(staging, target, driver):
    cups_idle()
    with tempfile.TemporaryDirectory(prefix=".previous-", dir=STATE) as backup:
        previous = Path(backup) / "driver"
        if target.exists():
            safe_state_directory(target)
            target.rename(previous)
        try:
            if staging is not None:
                staging.rename(target)
            reconfigure()
            if staging is not None:
                verify_visible(driver)
        except (OSError, subprocess.SubprocessError, DriverError):
            if target.exists():
                shutil.rmtree(target)
            if previous.exists():
                previous.rename(target)
            reconfigure()
            raise

def install(driver, stream):
    version = host_version()
    verify_abi(driver)
    safe_state_directory(STATE, create=True)
    safe_state_directory(STATE / version, create=True)
    with tempfile.TemporaryDirectory(prefix=".staging-", dir=STATE) as work:
        work = Path(work)
        tree = work / "tree"
        tree.mkdir()
        staged = 0
        for artifact, data in read_artifacts(stream, driver):
            for payload in deb_payload(archive_member(data, artifact.get("archive_member")), artifact):
                staged += stage_payload(payload, artifact, driver, tree)
        if not staged:
            raise DriverError("No vendor payload")
        extension_metadata(tree, driver, version)
        result = work / "driver"
        result.mkdir()
        image = result / (extension_name(driver) + ".raw")
        run([SQUASH, str(tree), str(image), "-noappend", "-no-progress", "-all-root", "-no-xattrs", "-processors", "2"])
        image.chmod(0o600)
        if not 0 < image.stat().st_size <= MAX_PAYLOAD:
            raise DriverError("Built extension exceeds the size limit")
        marker = {"schema": 1, "driver": driver["id"], "host": version,
                  "artifacts": [a["sha256"] for a in driver["artifacts"]], "image_sha256": hash_file(image)}
        (result / "manifest.json").write_text(json.dumps(marker) + "\n")
        publish(result, STATE / version / driver["id"], driver)

def remove(driver):
    # Remove all old image-local copies as well as the current one, so an
    # explicitly removed driver does not unexpectedly reappear after rollback.
    version = host_version()
    targets = []
    for directory in STATE.iterdir():
        if not VERSION.fullmatch(directory.name):
            continue
        safe_state_directory(directory)
        target = directory / driver["id"]
        if target.exists():
            safe_state_directory(target)
            targets.append(target)
    if not targets:
        return
    active_target = any(p.parent.name == version for p in targets)
    if active_target:
        cups_idle()
    with tempfile.TemporaryDirectory(prefix=".removed-", dir=STATE) as backup_dir:
        moved = []
        try:
            for target in targets:
                saved = Path(backup_dir) / target.parent.name
                target.rename(saved)
                moved.append((target, saved))
            if active_target:
                reconfigure()
        except (OSError, subprocess.SubprocessError, DriverError):
            for target, saved in reversed(moved):
                saved.rename(target)
            if active_target:
                reconfigure()
            raise

def main(args):
    if os.geteuid() != 0:
        raise DriverError("Administrator authorization required")
    if len(args) == 2 and args[0] == "generate":
        # Generator absence/mismatch must never prevent ordinary CUPS startup.
        try:
            generate(Path(args[1]))
        except (OSError, ValueError, KeyError, TypeError, DriverError):
            pass
        return
    if len(args) != 2 or args[0] not in ("install", "remove") or not ID.fullmatch(args[1]):
        raise DriverError("Unknown printer driver operation")
    driver = load_catalog().get(args[1])
    if driver is None:
        raise DriverError("Unknown printer driver")
    safe_state_directory(STATE, create=True)
    with (STATE / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if args[0] == "install":
            install(driver, sys.stdin.buffer)
        else:
            remove(driver)

if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, ValueError, KeyError, TypeError, tarfile.TarError, subprocess.SubprocessError, DriverError) as error:
        print(f"Printer driver operation failed: {error}", file=sys.stderr)
        sys.exit(1)

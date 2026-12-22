#!/usr/bin/python3 -I
"""Migrate a confirmed BLS installation. Never select an ESP by label alone."""
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parent))
from efi_policy import check_policy, fingerprint, require

SOURCE = Path("/usr/lib/tuxos/efi")
STATE = Path("/var/lib/tuxos/efi-update.json")
VARS = Path("/sys/firmware/efi/efivars")
GLOBAL = "8be4df61-93ca-11d2-aa0d-00e098032b8c"
IMAGE = "d719b2cb-3d3a-4596-a3bc-dad00e67656f"
LOADER = "4a67b082-0a4c-41cf-b6c7-440b29bb8c4f"
SHIM = "605dab50-e046-4300-abb6-3dd810dd8b23"
NAMES = ("BOOTX64.EFI", "grubx64.efi")
FALLBACK = Path("EFI/BOOT")


def var(name, guid=GLOBAL, optional=False):
    try:
        raw = (VARS / f"{name}-{guid}").read_bytes()
    except FileNotFoundError:
        if optional:
            return b""
        raise
    require(len(raw) > 4, "Truncated EFI variable " + name)
    return raw[4:]


def loader(name):
    return var("Loader" + name, LOADER).decode("utf-16-le").rstrip("\0").lower()


def firmware():
    secure = var("SecureBoot", optional=True)
    if not secure:
        # Some UEFI implementations have no Secure Boot support at all.
        # Missing SecureBoot alone is not evidence that verification is off.
        require(len(var("BootCurrent")) == 2 and
                not any(var(name, optional=True) for name in ("SetupMode", "PK", "KEK")) and
                not any(var(name, IMAGE, True) for name in ("db", "dbx")),
                "Inconsistent or unavailable firmware security state")
        secure = bytes(1)
    require(secure in (b"\0", b"\1"), "Unknown Secure Boot state")
    if secure == b"\1":
        require(var("SetupMode") == b"\0" and not var("MokSBStateRT", SHIM, True).strip(b"\0"),
                "Shim validation disabled")
    return (var("db", IMAGE, True), var("dbx", IMAGE, True),
            var("SbatLevelRT", SHIM, True), secure == b"\1")


def command(*args):
    return subprocess.check_output(args, text=True, timeout=30).strip()


def disk_identity(esp, root, uuid, devices):
    matches = [d for d in devices if d["partuuid"] == uuid]
    require(len(matches) == 1, "Ambiguous boot ESP")
    part, = matches
    require(part["path"] == esp and part["partlabel"] == "TUXOS_ESP" and
            part["parttype"] == "c12a7328-f81f-11d2-ba4b-00a0c93ec93b" and
            part["fstype"] == "vfat" and part["type"] == "part", "Unexpected ESP")
    parent = part["pkname"]
    disk, = [d for d in devices if d["path"] == parent and d["type"] == "disk"]
    for label in ("TUXOS_ROOT", "TUXOS_HOME", "TUXOS_ESP"):
        sibling, = [d for d in devices if d["pkname"] == parent and d["partlabel"] == label]
        if label == "TUXOS_ROOT" and root:
            require(sibling["path"] == root, "Root and ESP are on different disks")
    return disk, part


def inventory():
    fields = "PATH,TYPE,PKNAME,PARTUUID,PARTTYPE,PARTLABEL,FSTYPE,TRAN,RM,HOTPLUG,MOUNTPOINTS"
    return json.loads(command("lsblk", "-Jlp", "-o", fields))["blockdevices"]


def installed(esp):
    def mount(path):
        return str(Path(command("findmnt", "-rnM", str(path), "-o", "SOURCE")).resolve(strict=True))
    uuid = str(UUID(loader("DevicePartUUID")))
    disk, part = disk_identity(mount(esp), mount("/"), uuid, inventory())
    require(esp.stat().st_dev == Path(part["path"]).stat().st_rdev, "Changed mount")
    mapper = Path("/dev/mapper/tuxos-usr").resolve(strict=True)
    require("verity" in command("veritysetup", "status", "tuxos-usr").lower(),
            "Missing verity mapping")
    require(Path("/usr").stat().st_dev == mapper.stat().st_rdev and
            os.statvfs("/usr").f_flag & os.ST_RDONLY, "Unverified /usr mount")
    parent = Path("/sys/class/block", Path(disk["path"]).name).resolve(strict=True)
    slaves = list(Path("/sys/class/block", mapper.name, "slaves").iterdir())
    require(len(slaves) == 2 and all(p.resolve().parent == parent for p in slaves),
            "Verity devices do not belong to the boot disk")
    slot, = re.findall(r"(?:^|\s)tuxos.slot=(\d{14})(?=\s|$)", Path("/proc/cmdline").read_text())
    entry = esp / "loader/entries" / f"tuxos_{slot}.conf"
    require(entry.is_file() and f"IMAGE_VERSION={slot}" in Path("/usr/lib/os-release").read_text().splitlines(),
            "Boot has not been confirmed")
    # Never register a portable drive in the host's firmware, even with a fixed-disk USB bridge.
    usb = any(re.fullmatch(r"usb\d+", name) for name in parent.parts) or disk["tran"] == "usb"
    require(usb or (not disk["rm"] and not disk["hotplug"] and
                    (disk["tran"] in ("sata", "ata", "nvme") or "virtio" in str(parent))),
            "Unsupported boot transport")
    number = (Path("/sys/class/block", Path(part["path"]).name) / "partition").read_text().strip()
    return Boot(disk["path"], number, uuid, usb)


def sync_dir(path):
    fd = os.open(path, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def replace(path, data):
    # A failed write must never truncate a boot file. Re-read before and after rename.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as output:
        tmp = Path(output.name)
        try:
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        require(tmp.read_bytes() == data, "Staging readback failed")
        os.replace(tmp, path)
        sync_dir(path.parent)
        require(path.read_bytes() == data, "Final readback failed")
    finally:
        tmp.unlink(missing_ok=True)


def read_pair(folder):
    result = []
    for name in NAMES:
        file = folder / name
        require(0 < file.stat().st_size <= 8 * 1024**2, "Unexpected EFI binary size")
        result.append(file.read_bytes())
    return tuple(result)


def hashes(pair):
    return tuple(sha256(data).hexdigest() for data in pair)


def recovery_path(pair):
    return Path("EFI/TuxOS") / ("boot-" + sha256(b"".join(pair)).hexdigest()[:24])


def stage(esp, pair):
    # Content-addressed directories are independent of the operating system slots.
    directory = esp / recovery_path(pair)
    if not directory.exists():
        directory.mkdir()
        sync_dir(directory.parent)
    for name, data in zip(NAMES, pair):
        file = directory / name
        if file.exists():
            require(file.read_bytes() == data, "Existing recovery copy differs")
        else:
            replace(file, data)
    require(read_pair(directory) == pair, "Incomplete EFI pair")
    return directory.relative_to(esp)


def prune(esp, current, previous, policy):
    """Only after a confirmed fallback boot. Keep one usable earlier pair."""
    known = {fingerprint(item): item for item in previous}
    folders = []
    for folder in (esp / "EFI/TuxOS").glob("boot-*"):
        if not folder.is_dir() or {f.name for f in folder.iterdir()} != set(NAMES):
            continue
        pair = read_pair(folder)
        key = hashes(pair)
        if key in known and folder == esp / recovery_path(pair):
            folders.append((key, folder))
    keep = None
    for item in previous:
        key = fingerprint(item)
        if not any(found == key for found, _ in folders):
            continue
        try:
            check_policy([item, current], *policy)
        except ValueError:
            continue
        keep = key
        break
    for key, folder in folders:
        if key != keep and key != fingerprint(current) and hashes(read_pair(folder)) == key:
            for name in NAMES:
                (folder / name).unlink()
            folder.rmdir()
            sync_dir(folder.parent)


class Boot:
    def __init__(self, disk, number, uuid, portable):
        self.disk, self.number, self.uuid, self.portable = disk, number, uuid, portable

    def running(self, directory):
        return loader("ImageIdentifier").replace(chr(92), "/") == "/" + str(directory / NAMES[1]).lower()

    def option(self, number, directory):
        require(re.fullmatch("[0-9A-F]{4}", number), "Invalid boot number")
        raw = var("Boot" + number)
        label = ("TuxOS " + directory.name + "\0").encode("utf-16-le")
        path = ("/" + str(directory / NAMES[0])).replace("/", chr(92)).encode("utf-16-le")
        require(raw[6:].startswith(label) and UUID(self.uuid).bytes_le in raw and path in raw,
                "Unexpected firmware option")
        return sha256(raw).hexdigest()

    def create(self, directory):
        require(not self.portable and not var("BootNext", optional=True), "BootNext already reserved")
        order = var("BootOrder")
        before = set(VARS.glob("Boot????-" + GLOBAL))
        file = ("/" + str(directory / NAMES[0])).replace("/", chr(92))
        command("efibootmgr", "--create-only", "-d", self.disk, "-p", self.number,
                "-L", "TuxOS " + directory.name, "-l", file)
        new, = set(VARS.glob("Boot????-" + GLOBAL)) - before
        number = new.name[4:8]
        require(var("BootOrder") == order, "Unexpected BootOrder change")
        return dict(number=number, option=self.option(number, directory))

    def arm(self, number):
        require(not self.portable and not var("BootNext", optional=True), "BootNext in use")
        command("efibootmgr", "-n", number)
        require(var("BootNext") == int(number, 16).to_bytes(2, "little"), "BootNext failed")

    def confirm(self, trial, directory):
        number = trial["number"]
        require(not self.portable and self.option(number, directory) == trial["option"] and
                var("BootCurrent") == int(number, 16).to_bytes(2, "little") and
                not var("BootNext", optional=True) and self.running(directory),
                "Trial boot not confirmed. Leaving original loader in place")

    def cleanup(self, trial, directory):
        number = trial["number"]
        require(re.fullmatch("[0-9A-F]{4}", number), "Invalid trial")
        if not (VARS / ("Boot" + number + "-" + GLOBAL)).exists():
            return
        identifier = int(number, 16).to_bytes(2, "little")
        order = var("BootOrder")
        require(identifier != var("BootNext", optional=True) and
                identifier not in [order[i:i+2] for i in range(0, len(order), 2)],
                "Trial entry is in use elsewhere")
        require(not self.portable and self.option(number, directory) == trial["option"],
                "Firmware entry no longer belongs to TuxOS")
        command("efibootmgr", "-b", number, "-B")


def next_pair(before, target, previous):
    """Use only boot combinations that have already shipped together."""
    if before[0] == target[0] or before[1] == target[1]:
        return target
    # A skipped OTA may have carried a suitable intermediate release. Never
    # invent an untested pair, or roll back to a release older than the ESP.
    for item in previous:
        if fingerprint(item) == hashes(before):
            break
        for bridge in ((before[0], target[1]), (target[0], before[1])):
            if fingerprint(item) == hashes(bridge):
                return bridge
    raise ValueError("A two-component migration requires an intermediate release")


def update(esp, source, state, boot, policy, boot_id):
    manifest = json.loads((source / "pairs.json").read_text())
    current = manifest["current"]
    target = read_pair(source)
    require(hashes(target) == fingerprint(current), "Damaged EFI payload")
    fallback = esp / FALLBACK
    before = read_pair(fallback)
    known = [p for p in [current, *manifest["previous"]] if fingerprint(p) == hashes(before)]
    require(len(known) == 1, "Unknown or ambiguous installed loader pair")
    old, = known
    target = next_pair(before, target, manifest["previous"])
    step, = [p for p in [current, *manifest["previous"]] if fingerprint(p) == hashes(target)]
    check_policy([old, step, current], *policy)
    differences = [i for i in range(2) if before[i] != target[i]]
    # Replacing two files is not atomic on FAT. Require a separately qualified bridge.
    require(len(differences) <= 1, "A two-component migration requires an intermediate release")
    record = json.loads(state.read_text()) if state.exists() else {}
    if record:
        require(record["uuid"] == boot.uuid, "ESP identity changed")
    def save(phase, **extra):
        data = dict(uuid=boot.uuid, phase=phase, pair=hashes(target), boot_id=boot_id, **extra)
        replace(state, json.dumps(data).encode())

    require(shutil.disk_usage(esp).free >= 32 * 1024**2 + 3 * sum(map(len, target)),
            "Insufficient EFI space")
    trial = record.get("trial")
    if record.get("phase") == "failed" and differences:
        require(record["pair"] != list(hashes(target)), "This trial already failed")
    if trial:
        require(record["pair"] == list(hashes(target)), "Another boot trial is pending")
        require(record["boot_id"] != boot_id, "Reboot required for boot trial")
    elif not boot.running(FALLBACK):
        raise ValueError("Not booted through the TuxOS fallback loader")
    backup = stage(esp, before)
    directory = stage(esp, target) if differences else backup
    if not differences:
        if trial:
            # A power cut after the successful rename can leave a stale trial record.
            require(boot.running(FALLBACK), "Unexpected recovery boot")
            boot.cleanup(trial, directory)
        if record.get("phase") != "current" or record.get("pair") != list(hashes(target)):
            save("current")
        prune(esp, current, manifest["previous"], policy)
        return "current"
    if record.get("phase") == "awaiting-fallback":
        require(record["pair"] == list(hashes(before)) and record["boot_id"] != boot_id,
                "Previous fallback update not yet confirmed")
    if record.get("phase") == "current":
        # Never let an older /usr rollback restore an older loader generation.
        require(record["pair"] == list(hashes(before)), "Fallback changed outside TuxOS")
    if not boot.portable:
        if not trial:
            trial = boot.create(directory)
            try:
                save("trial", trial=trial)
                boot.arm(trial["number"])
            except (OSError, ValueError, subprocess.SubprocessError):
                # Never remove a BootNext target, even if efibootmgr timed out.
                boot.cleanup(trial, directory)
                save("failed")
                raise
            return "trial"
        if boot.running(FALLBACK):
            boot.cleanup(trial, directory)
            save("failed")
            raise ValueError("Trial failed. Original loader retained")
        boot.confirm(trial, directory)
    else:
        require(not trial, "Cannot confirm an internal trial on USB")
    require(read_pair(fallback) == before and read_pair(esp / directory) == target,
            "Boot files changed while staging")
    index, = differences
    replace(fallback / NAMES[index], target[index])
    require(read_pair(fallback) == target, "Fallback validation failed")
    if trial:
        boot.cleanup(trial, directory)
    save("awaiting-fallback")
    return "awaiting-fallback"


def repair(mount, uuid):
    """Explicit, live-only restoration on an already mounted, selected TuxOS ESP."""
    require("boot=live" in Path("/proc/cmdline").read_text().split(), "Live environment required")
    require(mount.is_mount() and mount != Path("/"),
            "Select a separate mounted TuxOS ESP")
    device = command("findmnt", "-rnM", str(mount), "-o", "SOURCE")
    devices = inventory()
    disk, _ = disk_identity(device, None, str(UUID(uuid)), devices)
    require(not any(any(d["mountpoints"]) for d in devices if
                    d["pkname"] == disk["path"] and d["path"] != device),
            "Other partitions on the repair disk are mounted")
    fd = os.open(mount, os.O_DIRECTORY | os.O_RDONLY)
    try:
        require(os.fstat(fd).st_dev == Path(device).stat().st_rdev, "Repair target changed")
        restore(Path(f"/proc/self/fd/{fd}"), SOURCE, firmware())
    finally:
        os.close(fd)


def restore(esp, source, policy):
    require(not (esp / "EFI/Microsoft").exists(), "Shared ESP")
    require(any((esp / "loader/entries").glob("tuxos_??????????????*.conf")), "No BLS slots")
    pair = read_pair(source)
    manifest = json.loads((source / "pairs.json").read_text())
    require(hashes(pair) == fingerprint(manifest["current"]), "Damaged repair media")
    check_policy([manifest["current"]], *policy)
    folder = esp / FALLBACK
    for index, name in enumerate(NAMES):
        file = folder / name
        if file.exists():
            require(file.stat().st_size <= 8 * 1024**2 and sha256(file.read_bytes()).hexdigest() in
                    {fingerprint(p)[index] for p in [manifest["current"], *manifest["previous"]]},
                    "Unknown EFI file, refusing to overwrite it")
    stage(esp, pair)
    folder.mkdir(exist_ok=True)
    for index in (1, 0):
        file = folder / NAMES[index]
        if not file.exists() or file.read_bytes() != pair[index]:
            replace(file, pair[index])
    require(read_pair(folder) == pair, "Repair verification failed")


def main(args):
    with open("/run/tuxos-efi-update.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if len(args) == 3 and args[0] == "--repair":
            repair(Path(args[1]).resolve(strict=True), args[2])
            return
        require(not args, "Usage: efi_update.py [--repair MOUNTPOINT ESP-PARTUUID]")
        esp = Path("/efi")
        boot = installed(esp)
        STATE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Pin the mount across writes, even when a USB drive is disconnected.
        fd = os.open(esp, os.O_DIRECTORY | os.O_RDONLY)
        try:
            require(os.fstat(fd).st_dev == Path("/dev/disk/by-partuuid", boot.uuid).stat().st_rdev,
                    "ESP changed before update")
            result = update(Path(f"/proc/self/fd/{fd}"), SOURCE, STATE, boot, firmware(),
                            Path("/proc/sys/kernel/random/boot_id").read_text().strip())
            print("TuxOS EFI:", result)
            return result
        finally:
            os.close(fd)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        main(sys.argv[1:])
    else:
        status = "blocked"
        try:
            status = main([])
        finally:
            report = Path("/run/tuxos-efi-status")
            replace(report, status.encode())
            report.chmod(0o644)

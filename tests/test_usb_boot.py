"""Run the initramfs shell with a fake sysfs, EFI variable and regular files."""
from pathlib import Path
import subprocess
import tempfile
import unittest
import uuid


class BootDisk(unittest.TestCase):
    slot = "20261221120000"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.dev = self.base/"dev"
        (self.dev/"disk/by-partuuid").mkdir(parents=True)
        (self.base/"sys/class/block").mkdir(parents=True)
        variables = self.base/"sys/firmware/efi/efivars"
        variables.mkdir(parents=True)
        self.efi = variables/"LoaderDevicePartUUID-4a67b082-0a4c-41cf-b6c7-440b29bb8c4f"
        for disk in ["nvme0n1p", "sda"]:
            identifier = str(uuid.uuid4())
            for i, label in enumerate(["TUXOS_ESP", "tuxos-"+self.slot, "verity-"+self.slot,
                                       "_empty", "_empty", "TUXOS_ROOT", "TUXOS_HOME"], 1):
                name = disk + str(i)
                part = self.base/"devices"/disk/name
                part.mkdir(parents=True)
                (part/"partition").write_text(str(i))
                (part/"uevent").write_text(f"DEVNAME={name}\nPARTNAME={label}\n")
                (self.base/"sys/class/block"/name).symlink_to(part)
                (self.dev/name).touch()
            (self.dev/"disk/by-partuuid"/identifier).symlink_to(self.dev/(disk+"1"))
        self.efi.write_bytes(b"\x07\0\0\0" + (identifier.upper()+"\0").encode("utf-16le"))

    def run_hook(self, cmdline=None):
        script = Path("live/boot-disk").read_text()
        script = script.replace(". /scripts/functions", "panic() { exit 91; }; udevadm() { :; }; sleep() { :; }")
        script = script.replace("/proc/cmdline", str(self.base/"cmdline"))
        script = script.replace("/sys/", str(self.base/"sys")+"/").replace("/dev/", str(self.dev)+"/")
        script = script.replace(str(self.dev/"null"), "/dev/null")
        script = script.replace(" -b ", " -f ")
        (self.base/"cmdline").write_text(cmdline or "tuxos.slot="+self.slot)
        return subprocess.run(["sh", "-c", script]).returncode

    def test_usb_and_internal_have_identical_partition_names(self):
        self.assertEqual(self.run_hook(), 0)
        for link, part in (("root",6), ("data",2), ("tree",3)):
            self.assertEqual((self.dev/("tuxos-"+link)).resolve(), self.dev/f"sda{part}")

    def test_no_fallback_to_internal_when_usb_slot_missing(self):
        (self.base/"devices/sda/sda2/uevent").write_text("PARTNAME=_empty\n")
        self.assertEqual(self.run_hook(), 91)
        self.assertFalse((self.dev/"tuxos-root").is_symlink())

    def test_duplicate_root_on_same_disk(self):
        (self.base/"devices/sda/sda4/uevent").write_text("PARTNAME=TUXOS_ROOT\n")
        self.assertEqual(self.run_hook(), 91)
        self.assertFalse((self.dev/"tuxos-root").is_symlink())

    def test_invalid_efi_identity(self):
        self.efi.write_bytes(bytes(4) + "../sda1".encode("utf-16le"))
        self.assertEqual(self.run_hook(), 91)
        self.assertFalse((self.dev/"tuxos-root").is_symlink())

    def test_live_boot_skips_disk_selection(self):
        self.assertEqual(self.run_hook("boot=live components nopersistence"), 0)
        self.assertFalse((self.dev/"tuxos-root").is_symlink())

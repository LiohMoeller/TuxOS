"""Form rules and the boundary between a visible drive and an installable target."""
import copy
import subprocess
import tempfile
from pathlib import Path
from unittest import TestCase, mock

from installer.model import account_errors, validate, plan
from tests.test_backend import helper


class AccountFeedback(TestCase):
    form = dict(name="Sascha M.", user="sascha", host="tuxos", password="R7zf!x5q",
                language=0, zone="Europe/Zurich", layout="ch", region="de_CH",
                disk="test", erase=True)

    def test_eight_codepoints_in_all_languages(self):
        for lang, line in enumerate(Path("installer/strings").read_text().splitlines()):
            self.assertIn("8", line.split("|")[21])
            self.assertNotIn("12", line.split("|")[21])
            for password in ("R7zf!x5q", "二七川日月星風山", "É97*ab$Ø", "x" * 250 + "abcde"):
                form = dict(self.form, password=password, language=lang)
                self.assertEqual(account_errors(form), {})
                validate(form, {form["zone"]})

    def test_reasons_and_worker_agree(self):
        for key, value, reason in [
            ("user", "Sascha", "user"), ("user", "sas cha", "user"), ("user", "root", "reserved"),
            ("user", "a" * 32, "user"), ("host", "-tux", "host"), ("host", "abc-", "host"),
            ("name", "  ", "name"), ("name", "X:Y", "name"), ("name", "", "required"),
            ("password", "äl#7Stü", "short"), ("password", "abcdaabc", "distinct"),
            ("password", "aaZZffh\n22", "control"), ("password", "é" * 126 + "abcd", "long"),
        ]:
            with self.subTest(key=key, reason=reason):
                form = dict(self.form, **{key: value})
                self.assertEqual(account_errors(form), {key: reason})
                with self.assertRaisesRegex(ValueError, key):
                    validate(form, {form["zone"]})

    def test_independent_errors(self):
        self.assertEqual(account_errors(dict(self.form, name="", user="live", password="abc")),
                         {"name": "required", "user": "reserved", "password": "short"})


class MountedUSB(TestCase):
    def setUp(self):
        self.layout = plan(1024**3, 1000, "20261222000000")
        self.disk = dict(type="disk", path="/dev/sdb", tran="usb", size=64*1024**3, ro=False,
                         rm=True, children=[dict(type="part", path="/dev/sdb1",
                             mountpoints=["/media/live/Work"], **{"maj:min": "8:17"})],
                         **{"maj:min": "8:16"})
        self.busy = "8:0"
        self.identity = "drive-one"
        self.enterContext(mock.patch.object(helper.Path, "is_mount", return_value=True))
        self.enterContext(mock.patch.object(helper, "run", side_effect=lambda *a:
                                           "/dev/sda" if a[0] == "findmnt" else self.busy))
        self.enterContext(mock.patch.object(helper, "identity", side_effect=lambda d: self.identity))
        self.enterContext(mock.patch.object(helper, "lsblk", side_effect=lambda: [copy.deepcopy(self.disk)]))
        self.command = self.enterContext(mock.patch.object(subprocess, "run"))

    def test_display_only_and_recheck(self):
        item, = helper.disks(self.layout)
        self.assertFalse(item["available"])
        self.assertTrue(item["canUnmount"])
        with self.assertRaises(ValueError):
            helper.selected_disk(self.layout, self.identity)
        self.command.side_effect = lambda *a, **kw: self.disk["children"][0].update(mountpoints=[None])
        helper.unmount_usb(self.layout, self.identity)
        self.assertEqual(self.command.call_args.args[0], ["/usr/bin/udisksctl", "unmount",
                         "--block-device", "/dev/sdb1", "--no-user-interaction"])
        self.assertEqual(helper.selected_disk(self.layout, self.identity)["path"], "/dev/sdb")

    def test_never_unmount_system_media_or_unrelated_paths(self):
        for point in ["/", "/boot", "/run/live/medium", "/home", "[SWAP]", "/media/other/SSD", "/mnt/foo"]:
            self.disk["children"][0]["mountpoints"] = [point]
            with self.subTest(point=point), self.assertRaises(ValueError):
                helper.unmount_usb(self.layout, self.identity)
        self.disk["children"][0]["mountpoints"] = ["/run/media/live/USB disk"]
        for self.busy in ["8:16", "8:17"]:
            self.assertEqual(list(helper.disks(self.layout)), [])
        self.busy = "8:0"
        for change in [dict(ro=True), dict(tran="sata"), dict(size=10)]:
            with mock.patch.dict(self.disk, change):
                self.assertEqual(list(helper.disks(self.layout)), [])
        self.command.assert_not_called()

    def test_fail_closed_when_busy_or_still_mounted(self):
        self.command.side_effect = subprocess.CalledProcessError(1, "udisksctl")
        with self.assertRaises(subprocess.CalledProcessError):
            helper.unmount_usb(self.layout, self.identity)
        self.command.side_effect = None
        with self.assertRaisesRegex(ValueError, "busy"):
            helper.unmount_usb(self.layout, self.identity)
        self.assertFalse(list(helper.disks(self.layout))[0]["available"])

    def test_live_usb_and_sibling_cannot_be_unmounted_even_by_id(self):
        self.disk["children"].append(dict(type="part", path="/dev/sdb2",
            mountpoints=["/media/live/Extras"], **{"maj:min": "8:18"}))
        for self.busy in ("8:16", "8:17", "8:18", "8:17 8:16"):
            with self.subTest(source=self.busy):
                self.assertEqual(list(helper.disks(self.layout)), [])
                with self.assertRaises(ValueError):
                    helper.unmount_usb(self.layout, self.identity)
                with self.assertRaises(ValueError):
                    helper.selected_disk(self.layout, self.identity)
        self.command.assert_not_called()

    def test_multiple_partitions_and_replacement(self):
        self.disk["children"].append(dict(type="part", path="/dev/sdb2",
            mountpoints=["/run/media/live/Data"], **{"maj:min": "8:18"}))
        original = copy.deepcopy(self.disk)
        def detach(args, **kwargs):
            for node in self.disk["children"]:
                if node["path"] == args[3]:
                    node["mountpoints"] = []
        self.command.side_effect = detach
        helper.unmount_usb(self.layout, self.identity)
        self.assertEqual(self.command.call_count, 2)
        self.disk = original
        self.command.reset_mock()
        def swap(*args, **kwargs):
            self.identity = "replacement"
        self.command.side_effect = swap
        with self.assertRaisesRegex(ValueError, "disk changed"):
            helper.unmount_usb(self.layout, "drive-one")
        self.command.assert_called_once()

class LiveSession(TestCase):
    def test_live_overlay_protects_whole_disk_for_partition_or_whole_media(self):
        source = Path("live/session").read_text()
        script = source[source.index("source_id="):source.index('mkdir -p "$rootmnt/opt"')]
        for dev, disk in [("sdb/sdb1", "sdb"), ("sdc", "sdc"), ("nvme0n1/nvme0n1p1", "nvme0n1")]:
            with self.subTest(dev=dev), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                path = root/dev
                path.mkdir(parents=True)
                if "/" in dev:
                    (path/"partition").touch()
                (root/"8:1").symlink_to(path)
                (root/"mountinfo").write_text("23 44 8:1 / /run/live/medium ro - iso9660 /dev/usb ro\n")
                local = script.replace("/sys/dev/block/", tmp+"/").replace("/proc/self/mountinfo",
                    tmp+"/mountinfo").replace("/run/tuxos-medium-", tmp+"/tuxos-medium-")
                subprocess.run(["sh", "-ec", local], env={"rootmnt": tmp}, check=True)
                self.assertTrue((root/("tuxos-medium-"+disk)).exists())
                rules = (root/"etc/udev/rules.d/99-tuxos-live-medium.rules").read_text()
                for match in ("KERNEL", "KERNELS"):
                    self.assertIn(f'{match}=="{disk}", ENV{{UDISKS_IGNORE}}="1"', rules)

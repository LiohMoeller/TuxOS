"""Inject failures into the real EFI migration, using files and a recording firmware."""
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import uuid

from config import efi_update as efi
from config import efi_policy as policy


def esl(kind, value):
    return struct.pack("<16sIII", uuid.UUID(kind).bytes_le, 44+len(value), 0,
                       16+len(value)) + bytes(16) + value


def info(pair):
    def component(data, role):
        return dict(sha256=efi.sha256(data).hexdigest(),
                    authenticode=efi.sha256(b"auth"+data).hexdigest(),
                    sbat={role: 4},
                    certificates=[[efi.sha256(b"ca").hexdigest(),
                                   efi.sha256(b"tbs").hexdigest()]])
    return dict(shim=component(pair[0], "shim"), loader=component(pair[1], "systemd-boot"),
                policies=[{"shim": 3}, {"shim": 4}])


class Firmware:
    def __init__(self):
        self.uuid = str(uuid.uuid4())
        self.portable = False
        self.calls = []
        self.path = efi.FALLBACK

    def running(self, path):
        return path == self.path

    def create(self, path):
        self.calls.append("create")
        self.candidate = path
        return dict(number="0080")

    def arm(self, number):
        self.calls.append("arm")

    def confirm(self, trial, path):
        self.calls.append("confirm")
        if not self.running(path):
            raise ValueError("Unexpected trial boot")

    def cleanup(self, trial, path):
        self.calls.append("cleanup")


def put(folder, pair):
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in zip(efi.NAMES, pair):
        (folder/name).write_bytes(data)


class Migration(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        base = Path(folder.name)
        self.esp = base / "esp"
        self.source = base / "source"
        self.state = base / "state"
        self.fallback = self.esp / efi.FALLBACK
        (self.esp / "EFI/TuxOS").mkdir(parents=True)
        self.old = (b"shim", b"old")
        self.new = (b"shim", b"new")
        self.boot = Firmware()
        self.policy = [esl(policy.X509, b"ca"), b"", b"sbat,1,20260501\nshim,4\n", True]
        self.setup_pair()

    def setup_pair(self):
        put(self.fallback, self.old)
        put(self.source, self.new)
        self.history = dict(current=info(self.new), previous=[info(self.old)])
        self.write_history()

    def write_history(self):
        (self.source/"pairs.json").write_text(json.dumps(self.history))

    def run_update(self, n=1):
        return efi.update(self.esp, self.source, self.state, self.boot, self.policy, str(n))

    def refuses(self):
        before = efi.read_pair(self.fallback)
        with self.assertRaises((ValueError, OSError, struct.error)):
            self.run_update()
        self.assertEqual(efi.read_pair(self.fallback), before)
        self.assertEqual(self.boot.calls, [])

    def test_internal_two_phase_and_confirmation(self):
        self.assertEqual(self.run_update(), "trial")
        self.assertEqual(self.boot.calls, ["create", "arm"])
        self.assertEqual(efi.read_pair(self.fallback), self.old)
        with self.assertRaisesRegex(ValueError, "Reboot required"):
            self.run_update()
        self.boot.path = self.boot.candidate
        self.assertEqual(self.run_update(2), "awaiting-fallback")
        self.assertEqual(efi.read_pair(self.fallback), self.new)
        self.assertEqual(self.boot.calls, ["create", "arm", "confirm", "cleanup"])
        self.boot.path = efi.FALLBACK
        self.assertEqual(self.run_update(3), "current")
        with patch.object(efi, "replace", side_effect=AssertionError):
            self.assertEqual(self.run_update(4), "current")

    def test_failed_firmware_trial_never_rearms(self):
        self.run_update()
        for n in (2, 3):
            with self.assertRaisesRegex(ValueError, "failed"):
                self.run_update(n)
            self.assertEqual(efi.read_pair(self.fallback), self.old)
        self.assertEqual(self.boot.calls.count("arm"), 1)

    def test_external_preserves_both_and_never_calls_firmware(self):
        self.boot.portable = True
        self.assertEqual(self.run_update(), "awaiting-fallback")
        self.assertEqual(efi.read_pair(self.fallback), self.new)
        copies = [efi.read_pair(path) for path in (self.esp/"EFI/TuxOS").glob("boot-*")]
        self.assertCountEqual(copies, [self.old, self.new])
        self.assertEqual(self.run_update(2), "current")
        self.assertEqual(self.boot.calls, [])

    def test_shim_only(self):
        self.new = (b"new shim", self.old[1])
        self.setup_pair()
        self.boot.portable = True
        self.run_update()
        self.assertEqual(efi.read_pair(self.fallback), self.new)

    def test_incompatible_simultaneous_transition_refused(self):
        self.new = (b"new shim", b"new")
        self.setup_pair()
        self.refuses()

    def test_skipped_release_uses_only_previously_shipped_bridge(self):
        self.new = (b"new shim", b"new")
        self.setup_pair()
        bridge = (b"shim", b"new")
        self.history["previous"].insert(0, info(bridge))
        self.write_history()
        self.boot.portable = True
        self.run_update()
        self.assertEqual(efi.read_pair(self.fallback), bridge)
        with self.assertRaisesRegex(ValueError, "not yet confirmed"):
            self.run_update()
        self.run_update(2)
        self.assertEqual(efi.read_pair(self.fallback), self.new)
        self.assertEqual(self.run_update(3), "current")

    def test_foreign_file(self):
        put(self.fallback, (b"foreign", b"old"))
        self.refuses()

    def test_damaged_payload(self):
        put(self.source, (b"shim", b"changed"))
        self.refuses()

    def test_old_os_cannot_downgrade(self):
        put(self.fallback, self.new)
        put(self.source, self.old)
        self.history = dict(current=info(self.old), previous=[])
        self.write_history()
        self.refuses()

    def test_low_space(self):
        with patch.object(efi.shutil, "disk_usage") as usage:
            usage.return_value.free = 512
            self.refuses()

    def test_live_restore_missing_shim_keeps_bls_files(self):
        entries = self.esp/"loader/entries"
        entries.mkdir(parents=True)
        entry = entries/"tuxos_20261222123456.conf"
        entry.write_text("preserve")
        (self.fallback/efi.NAMES[0]).unlink()
        efi.restore(self.esp, self.source, self.policy)
        self.assertEqual(efi.read_pair(self.fallback), self.new)
        self.assertEqual(entry.read_text(), "preserve")

    def test_live_repair_never_overwrites_foreign_loader(self):
        entries = self.esp/"loader/entries"
        entries.mkdir(parents=True)
        (entries/"tuxos_20261222123456.conf").touch()
        put(self.fallback, (b"other", b"old"))
        with self.assertRaisesRegex(ValueError, "Unknown EFI"):
            efi.restore(self.esp, self.source, self.policy)
        self.assertEqual(efi.read_pair(self.fallback), (b"other", b"old"))

    def test_bootnext_failure_does_not_loop(self):
        with patch.object(self.boot, "arm", side_effect=OSError("read-only NVRAM")):
            with self.assertRaises(OSError):
                self.run_update()
        with self.assertRaisesRegex(ValueError, "failed"):
            self.run_update(2)
        self.assertEqual(self.boot.calls, ["create", "cleanup"])
        self.assertEqual(efi.read_pair(self.fallback), self.old)

    def test_wrong_loader(self):
        self.boot.path = Path("EFI/other")
        self.refuses()

    def test_no_secure_runtime_policy(self):
        self.policy[2] = b""
        self.refuses()

    def test_nonsecure_without_db(self):
        self.policy = [b"", b"", b"", False]
        self.assertEqual(self.run_update(), "trial")

    def test_unknown_ca(self):
        self.policy[0] = esl(policy.X509, b"unrelated")
        self.refuses()

    def test_runtime_sbat(self):
        self.policy[2] += b"systemd-boot,5\n"
        self.refuses()

    def test_new_shim_would_revoke_old(self):
        self.new = (b"new shim", b"old")
        self.setup_pair()
        self.history["current"]["policies"][1]["shim"] = 5
        self.history["current"]["shim"]["sbat"]["shim"] = 5
        self.write_history()
        self.refuses()

    def test_dbx_revocations_and_malformed_entries(self):
        for data in (esl(policy.SHA256, efi.sha256(b"authold").digest()),
                     esl(policy.SHA256, efi.sha256(b"authnew").digest()),
                     esl(policy.X509_SHA256, efi.sha256(b"tbs").digest() + bytes(16)),
                     esl(policy.X509, b"ca"), b"x", bytes(40),
                     esl(str(uuid.uuid4()), b"unknown")):
            with self.subTest(data=data):
                self.policy[1] = data
                self.refuses()

    def test_usb_interruption_at_each_rename(self):
        self.boot.portable = True
        rename = efi.os.replace
        for offset in range(1, 7):
            with self.subTest(offset=offset):
                for path in (self.esp/"EFI/TuxOS").glob("boot-*"):
                    efi.shutil.rmtree(path)
                put(self.fallback, self.old)
                self.state.unlink(missing_ok=True)
                count = 0
                def cut(tmp, final):
                    nonlocal count
                    count += 1
                    if count == offset:
                        raise OSError("power loss")
                    rename(tmp, final)
                with patch.object(efi.os, "replace", side_effect=cut):
                    with self.assertRaises(OSError):
                        self.run_update()
                self.assertIn(efi.read_pair(self.fallback), [self.old, self.new])
                self.run_update(2)
                self.assertEqual(efi.read_pair(self.fallback), self.new)
                self.assertFalse(self.boot.calls)

    def test_trial_on_another_esp(self):
        self.run_update()
        self.boot = Firmware()
        self.refuses()

    def test_foreign_bootnext(self):
        boot = efi.Boot("/dev/vda", "1", self.boot.uuid, False)
        with patch.object(efi, "var", return_value=b"\x01\x00"), patch.object(efi, "command") as call:
            with self.assertRaises(ValueError):
                boot.create(Path("EFI/TuxOS/candidate"))
            call.assert_not_called()

    def test_wrong_bootcurrent_or_path(self):
        boot = efi.Boot("/dev/vda", "1", self.boot.uuid, False)
        for current, running in ((b"\x01\0", True), (b"\x80\0", False)):
            with patch.object(efi, "var", side_effect=[current, b""]), \
                 patch.object(boot, "option", return_value="ours"), \
                 patch.object(boot, "running", return_value=running):
                with self.assertRaises(ValueError):
                    boot.confirm({"number":"0080", "option":"ours"}, Path("unused"))

    def test_usb_disk_identity_and_duplicate_uuid(self):
        devices = []
        for disk in ("/dev/sda", "/dev/sdb"):
            devices.append(dict(type="disk", path=disk, pkname=None, partuuid=None))
            for i, label in enumerate(("ESP", "ROOT", "HOME"), 1):
                devices.append(dict(type="part", path=disk+str(i), pkname=disk, partuuid=str(uuid.uuid4()),
                                    parttype="c12a7328-f81f-11d2-ba4b-00a0c93ec93b",
                                    fstype="vfat", partlabel="TUXOS_"+label))
        identity = devices[5]["partuuid"]
        args = ("/dev/sdb1", "/dev/sdb2", identity, devices)
        self.assertEqual(efi.disk_identity(*args)[0]["path"], "/dev/sdb")
        with self.assertRaises(ValueError):
            efi.disk_identity("/dev/sdb1", "/dev/sda2", identity, devices)
        devices[1]["partuuid"] = identity
        with self.assertRaises(ValueError):
            efi.disk_identity(*args)


    def test_efi_variables_reject_reused_boot_number(self):
        directory = Path("EFI/TuxOS/boot-test")
        boot = efi.Boot("/dev/vda", "1", self.boot.uuid, False)
        number = "0004"
        label = ("TuxOS " + directory.name + chr(0)).encode("utf-16-le")
        path = ("/" + str(directory / efi.NAMES[0])).replace("/", chr(92)).encode("utf-16-le")
        raw = bytes(6) + label + uuid.UUID(boot.uuid).bytes_le + path
        with patch.object(efi, "VARS", self.source), patch.object(efi, "command") as command:
            option = self.source/("Boot" + number + "-" + efi.GLOBAL)
            option.write_bytes(bytes(4)+raw)
            (self.source/("BootOrder-"+efi.GLOBAL)).write_bytes(bytes(4)+bytes([1,0]))
            trial = dict(number=number, option=boot.option(number,directory))
            option.write_bytes(bytes(4)+raw+b"changed")
            with self.assertRaisesRegex(ValueError, "no longer belongs"):
                boot.cleanup(trial, directory)
            command.assert_not_called()

    def test_power_cut_before_firmware_confirmation(self):
        self.run_update()
        self.boot.path = self.boot.candidate
        rename = efi.os.replace
        def cut(tmp, final):
            if final == self.fallback / efi.NAMES[1]:
                raise OSError("I/O failure")
            rename(tmp, final)
        with patch.object(efi.os, "replace", side_effect=cut):
            with self.assertRaises(OSError):
                self.run_update(2)
        self.assertEqual(efi.read_pair(self.fallback), self.old)
        self.boot.path = efi.FALLBACK
        with self.assertRaisesRegex(ValueError, "Trial failed"):
            self.run_update(3)
        self.assertEqual(self.boot.calls.count("arm"), 1)

    def test_interrupted_state_after_verified_switch(self):
        self.run_update()
        self.boot.path = self.boot.candidate
        rename = efi.os.replace
        def cut(tmp, final):
            if final == self.state:
                raise OSError("I/O failure")
            rename(tmp, final)
        with patch.object(efi.os, "replace", side_effect=cut):
            with self.assertRaises(OSError):
                self.run_update(2)
        self.boot.path = efi.FALLBACK
        self.assertEqual(efi.read_pair(self.fallback), self.new)
        self.assertEqual(self.run_update(3), "current")
        self.assertEqual(self.boot.calls.count("arm"), 1)

    def test_payload_changed_during_trial(self):
        self.run_update()
        self.boot.path = self.boot.candidate
        put(self.esp/self.boot.candidate, (b"shim", b"other"))
        with self.assertRaisesRegex(ValueError, "differs"):
            self.run_update(2)
        self.assertEqual(efi.read_pair(self.fallback), self.old)

    def test_efi_report_languages(self):
        from config.efi_notice import MESSAGES
        self.assertEqual(set(MESSAGES), set("de en fr it es nl pt ja".split()))
        self.assertTrue(all(len(pair) == 2 and all(pair) for pair in MESSAGES.values()))

    def test_no_embedded_binary_digests_and_no_etc_activation(self):
        for path in ("config/efi_update.py", "config/efi_policy.py", "scripts/efi-history",
                     "scripts/pack", "scripts/efi-metadata.py"):
            self.assertNotRegex(Path(path).read_text(), r"(?i)\b[a-f0-9]{64}\b")
        pack = Path("scripts/pack").read_text()
        self.assertIn("usr/lib/systemd/system", pack)
        self.assertIn("timers.target.wants/tuxos-efi-update.timer", pack)
        self.assertLess(pack.index("bash scripts/efi-history"), pack.index('pack_system "$base"'))
        self.assertIn("gpgv --keyring", Path("scripts/efi-history").read_text())

    def test_retire_only_known_obsolete_pairs_after_confirmation(self):
        older = (b"shim", b"earlier loader")
        unknown = (b"unrelated", b"loader")
        self.history["previous"].append(info(older))
        self.write_history()
        obsolete = self.esp / efi.stage(self.esp, older)
        foreign = self.esp / efi.stage(self.esp, unknown)
        self.boot.portable = True
        self.run_update()
        self.assertTrue(obsolete.exists())
        self.run_update(2)
        self.assertFalse(obsolete.exists())
        self.assertEqual(efi.read_pair(foreign), unknown)
        for pair in (self.old, self.new):
            self.assertEqual(efi.read_pair(self.esp/efi.recovery_path(pair)), pair)

    def test_revoke_reserve_only_after_new_boot(self):
        self.boot.portable = True
        self.run_update()
        self.policy[1] = esl(policy.SHA256, efi.sha256(b"authold").digest())
        self.assertEqual(self.run_update(2), "current")
        self.assertFalse((self.esp/efi.recovery_path(self.old)).exists())
        self.assertEqual(efi.read_pair(self.fallback), self.new)

    def test_firmware_without_secure_boot_support(self):
        with patch.object(efi, "VARS", self.source):
            with self.assertRaises(FileNotFoundError):
                efi.firmware()
            (self.source/("BootCurrent-"+efi.GLOBAL)).write_bytes(bytes(6))
            self.assertEqual(efi.firmware(), (b"", b"", b"", False))
            for name, guid in (("SetupMode", efi.GLOBAL), ("PK", efi.GLOBAL),
                               ("KEK", efi.GLOBAL), ("db", efi.IMAGE), ("dbx", efi.IMAGE)):
                path = self.source/(name+"-"+guid)
                path.write_bytes(bytes(5))
                with self.assertRaisesRegex(ValueError, "Inconsistent"):
                    efi.firmware()
                path.unlink()

    def test_invalid_secure_boot_value_is_not_disabled(self):
        with patch.object(efi, "VARS", self.source):
            path = self.source/("SecureBoot-"+efi.GLOBAL)
            for raw in (bytes(4), bytes(4)+bytes([2]), bytes(6)):
                path.write_bytes(raw)
                with self.assertRaises(ValueError):
                    efi.firmware()

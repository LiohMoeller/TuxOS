"""Test the real request boundary with no device and no subprocess access."""
import importlib.machinery
import importlib.util
import os
from pathlib import Path
import secrets
import sys
import tempfile
from unittest import TestCase, mock

from installer import model

loader=importlib.machinery.SourceFileLoader("helper","installer/backend")
helper=importlib.util.module_from_spec(importlib.util.spec_from_loader("helper",loader))
with mock.patch.dict(sys.modules,{"model":model}),mock.patch.object(sys,"path",sys.path.copy()):
    loader.exec_module(helper)


class Boundary(TestCase):
    def setUp(self):
        self.request=dict(user="testuser",host="tuxos",name="QA",password=secrets.token_urlsafe(20),
                          region="fr_CH",layout="ch(fr)",zone="Europe/Zurich",disk="arbitrary",erase=True)
        ctx=tempfile.TemporaryDirectory()
        self.addCleanup(ctx.cleanup)
        self.work=Path(ctx.name)
        blocked=mock.patch.object(helper,"run",side_effect=AssertionError("must never run"))
        self.calls=blocked.start()
        self.addCleanup(blocked.stop)

    def test_ci_disk_guard_allows_only_serial_tagged_qemu_virtual_buses(self):
        cases = ("/dev/vda", "/dev/sda", "/dev/nvme0n1")
        with mock.patch.object(helper.Path, "read_text", return_value="QEMU"):
            for path in cases:
                target={"path":path,"id":path+"|252:0|123|TUXOSTEST|64000000000"}
                with self.subTest(path=path):
                    self.assertTrue(helper.is_ci_test_disk(target))
            for target in (
                {"path":"/dev/sdb","id":"/dev/sdb|8:16|123|TUXOSTEST|64000000000"},
                {"path":"/dev/vda","id":"/dev/vda|252:0|123|OTHER|64000000000"},
                {"path":"/dev/vda","id":"malformed"},
            ):
                with self.subTest(target=target):
                    self.assertFalse(helper.is_ci_test_disk(target))
        with mock.patch.object(helper.Path, "read_text", return_value="Dell Inc."):
            self.assertFalse(helper.is_ci_test_disk(
                {"path":"/dev/vda","id":"/dev/vda|252:0|123|TUXOSTEST|64000000000"}))

    def test_partition_paths_require_unique_complete_layout(self):
        device={"children":[
            {"partlabel":"TUXOS_ROOT","path":"/dev/vda1"},
            {"partlabel":"TUXOS_HOME","path":"/dev/vda2"},
            {"partlabel":"TUXOS_ESP","path":"/dev/vda3"},
            {"partlabel":"tuxos-20261218070000","path":"/dev/vda4"},
            {"partlabel":"verity-20261218070000","path":"/dev/vda5"},
        ]}
        self.assertEqual(helper.partition_paths(device)["TUXOS_HOME"],"/dev/vda2")
        version="20261218070000"
        self.assertEqual(helper.partition_paths(device,version)["verity-"+version],"/dev/vda5")
        inactive=dict(device,children=device["children"]+[
            {"partlabel":"_empty","path":"/dev/vda6"},
            {"partlabel":"_empty","path":"/dev/vda7"},
            {"partlabel":"","path":"/dev/vda8"},
        ])
        self.assertEqual(helper.partition_paths(inactive,version)["TUXOS_ROOT"],"/dev/vda1")
        incomplete=dict(device,children=device["children"][:-1])
        with self.assertRaisesRegex(ValueError,"partition layout"):
            helper.partition_paths(incomplete,version)
        duplicate=dict(device,children=device["children"]+[{"partlabel":"TUXOS_HOME","path":"/dev/vda6"}])
        with self.assertRaisesRegex(ValueError,"partition layout"):
            helper.partition_paths(duplicate)
        with self.assertRaisesRegex(ValueError,"partition layout"):
            helper.partition_paths({"children":[{"partlabel":"TUXOS_ROOT","path":"/dev/vda1"}]})

    def test_selected_disk_requires_exact_stable_identity(self):
        disk={"id":"stable-id","path":"/dev/vda"}
        with mock.patch.object(helper,"disks",return_value=iter([disk])):
            self.assertEqual(helper.selected_disk([], "stable-id"),disk)
        with mock.patch.object(helper,"disks",return_value=iter([])):
            with self.assertRaisesRegex(ValueError,"disk changed"):
                helper.selected_disk([], "stable-id")
        with mock.patch.object(helper,"disks",return_value=iter([disk,disk])):
            with self.assertRaisesRegex(ValueError,"disk changed"):
                helper.selected_disk([], "stable-id")

    def test_inventory_preserves_raw_topology_for_backend_only(self):
        disk={"path":"/dev/vda","maj:min":"252:0","size":64000000000,
              "children":[{"type":"part","path":"/dev/vda1","maj:min":"252:1","partlabel":"TUXOS_ROOT"}]}
        with mock.patch.object(helper.Path,"is_mount",return_value=True), \
                mock.patch.object(helper,"run",side_effect=["/dev/sr0","11:0"]*2), \
                mock.patch.object(helper,"lsblk",return_value=[disk]), \
                mock.patch.object(helper,"eligible",return_value=True), \
                mock.patch.object(helper,"identity",return_value="stable-id"):
            ui=list(helper.disks([]))[0]
            raw=helper.selected_disk([], "stable-id")
            self.assertNotIn("children",ui)
            self.assertEqual(raw["children"],disk["children"])

    def test_no_consent(self):
        for flag in (False,1,"yes",None):
            with self.subTest(erase=flag),self.assertRaises(ValueError):
                helper.install(dict(self.request,erase=flag),[],"",self.work)
        self.calls.assert_not_called()

    def test_invalid_input_before_any_command(self):
        for field,val in [("user","root"),("host","--help"),("layout","../"),("password",""),("zone","/tmp")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                helper.install(dict(self.request,**{field:val}),[],"",self.work)
        self.calls.assert_not_called()

    def test_absent_medium(self):
        with mock.patch.object(helper,"MEDIA",self.work),self.assertRaises(ValueError):
            list(helper.disks([]))
        self.calls.assert_not_called()

    def test_fstab_is_bound_to_target_partitions(self):
        from uuid import uuid4
        (self.work/"etc").mkdir()
        parts = [dict(partlabel=label, partuuid=str(uuid4()))
                 for label in ("TUXOS_ROOT", "TUXOS_HOME", "TUXOS_ESP")]
        helper.write_fstab(self.work, {"children": parts[::-1]})
        path = self.work/"etc/fstab"
        content = path.read_text()
        self.assertEqual([line.split()[:2] for line in content.splitlines()],
                         [["PARTUUID="+p["partuuid"], mount]
                          for p, mount in zip(parts, ("/", "/home", "/efi"))])
        for bad in ("", None, "../other", parts[0]["partuuid"]):
            parts[-1]["partuuid"] = bad
            with self.assertRaises(ValueError):
                helper.write_fstab(self.work, {"children": parts})
            self.assertEqual(path.read_text(), content)

    def test_french_swiss_settings(self):
        for path in ["etc/default","etc/xdg"]:
            (self.work/path).mkdir(parents=True)
        helper.settings(self.work,dict(self.request,language=2))
        etc=self.work/"etc"
        self.assertEqual((etc/"locale.conf").read_text(),"LANG=fr_CH.UTF-8\n")
        self.assertEqual((etc/"xdg/plasma-localerc").read_text(),"[Translations]\nLANGUAGE=fr\n")
        self.assertEqual(os.readlink(etc/"localtime"),"/usr/share/zoneinfo/Europe/Zurich")
        values=dict(line.split("=",1) for line in (etc/"default/keyboard").read_text().splitlines())
        self.assertEqual((values["XKBLAYOUT"],values["XKBVARIANT"]),('"ch"','"fr"'))
        self.assertNotIn(self.request["password"],"".join(f.read_text() for f in etc.rglob("*") if f.is_file() and not f.is_symlink()))

    def test_all_regions_match_pam_and_systemd(self):
        etc=self.work/"etc"
        (etc/"default").mkdir(parents=True)
        (etc/"xdg").mkdir()
        seed=self.work/"live"
        seed.write_text("unchanged")
        (etc/"locale.conf").symlink_to(seed)
        (etc/"default/locale").symlink_to(seed)
        for region,layout in model.REGIONS.items():
            with self.subTest(locale=region):
                helper.settings(self.work,dict(self.request,region=region,layout=layout))
                for f in ("locale.conf","default/locale"):
                    self.assertEqual((etc/f).read_text(),f"LANG={region}.UTF-8\n")
                self.assertEqual(seed.read_text(),"unchanged")

    def test_untrusted_signature_stops_before_planning(self):
        from subprocess import CalledProcessError
        from contextlib import redirect_stdout
        import io
        with mock.patch.object(helper,"MEDIA",self.work),mock.patch.object(helper,"disks") as scan, \
                mock.patch.object(helper.os,"chdir"),redirect_stdout(io.StringIO()):
            self.calls.side_effect=CalledProcessError(1,["openssl"])
            with self.assertRaises(CalledProcessError):
                helper.install(self.request,[],"",self.work)
            scan.assert_not_called()
            self.assertEqual(list(self.work.iterdir()),[])
            self.assertEqual(self.calls.call_count,1)

    def test_disk_replacement_between_plan_and_write(self):
        from contextlib import redirect_stdout
        import io
        serial="|TUXOSTEST|"
        first=dict(id="/dev/vda|252:0|123"+serial+"64000",path="/dev/vda")
        other=dict(id="/dev/vda|252:0|124"+serial+"64000",path="/dev/vda")
        self.request["disk"]=first["id"]
        def read(p):
            if p.name=="hash": return "0"*64
            if p.name=="sys_vendor": return "QEMU"
            raise AssertionError("unrecognized file")
        self.calls.side_effect=None
        with mock.patch.object(helper,"MEDIA",self.work),mock.patch.object(helper.os,"chdir"), \
                mock.patch.object(helper,"confirm") as confirmation, \
                mock.patch.object(helper,"reserve_disk"), \
                mock.patch.object(helper,"check_idle"), \
                mock.patch.object(helper,"disks",side_effect=[[first],[first],[other]]), \
                mock.patch.object(Path,"read_text",read),redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(ValueError,"disk changed"):
                helper.install(self.request,[],"",self.work)
        confirmation.assert_called_once_with(first,1)
        plans=[c.args for c in self.calls.call_args_list if c.args[0]=="systemd-repart"]
        self.assertEqual(len(plans),1)
        self.assertIn("--dry-run=yes",plans[0])
        self.assertNotIn(self.request["password"],repr(self.calls.call_args_list))

    def test_home_binding_required_before_any_copy(self):
        import json
        machine=secrets.token_hex(16)
        other=secrets.token_hex(16)
        record=dict(userName="testuser",binding={machine:dict(uid=60123)},signature=[{}])
        state=self.work/"state"
        state.mkdir()
        root=self.work/"target"
        root.mkdir()
        for change,identifier in [({},other),({}, "0"*32),({}, "../../"),
                                   (dict(signature=[]),machine),(dict(secret={}),machine),
                                   (dict(userName="someone"),machine),(dict(binding={}),machine)]:
            with self.subTest(rejected=list(change.keys())):
                (state/"testuser.identity").write_text(json.dumps(dict(record,**change)))
                with self.assertRaises(ValueError):
                    helper.install_identity(root,state,"testuser",identifier)
                self.assertEqual(list(root.iterdir()),[])

    def test_reservation_releases_on_repart_failure(self):
        target=dict(path="/dev/nvme0n1")
        rule=self.work/"udev/rules.d/99-test.rules"
        marker=self.work/"tuxos-reserved-nvme0n1"
        with mock.patch.object(helper,"RULE",rule), mock.patch.object(helper,"refresh") as refresh, \
                mock.patch.object(helper.os,"open",return_value=123),mock.patch.object(helper.os,"close") as close, \
                mock.patch.object(helper,"check_fd"),mock.patch.object(helper.fcntl,"flock") as flock:
            with self.assertRaisesRegex(RuntimeError,"repart"):
                with helper.reserve_disk(target) as fd:
                    self.assertTrue(marker.exists())
                    self.assertIn('KERNELS=="nvme0n1"',rule.read_text())
                    self.assertNotIn("sda",rule.read_text())
                    flock.assert_not_called()
                    raise RuntimeError("repart")
            close.assert_called_once_with(123)
            self.assertFalse(rule.exists())
            self.assertFalse(marker.exists())
            self.assertEqual(refresh.call_args_list,[mock.call("nvme0n1")]*2)

    def test_write_failure_unlocks(self):
        with mock.patch.object(helper,"check_fd"),mock.patch.object(helper.fcntl,"flock") as flock:
            with self.assertRaises(OSError):
                with helper.locked(42,{}):
                    raise OSError("write")
            self.assertEqual(flock.call_args_list,[mock.call(42,helper.fcntl.LOCK_EX|helper.fcntl.LOCK_NB),
                                                   mock.call(42,helper.fcntl.LOCK_UN)])

    def test_same_name_different_partition_offset(self):
        target=dict(id="id",children=[dict(path="/dev/vda1",start=2048)])
        with mock.patch.object(helper,"selected_disk",return_value=dict(target,children=[dict(path="/dev/vda1",start=4096)])):
            with self.assertRaisesRegex(ValueError,"partition changed"):
                helper.unchanged([],target)

    def test_foreign_mount(self):
        import stat
        self.calls.side_effect=None
        self.calls.return_value="8:2"
        with mock.patch.object(Path,"is_mount",return_value=True), \
                mock.patch.object(os,"stat",return_value=mock.Mock(st_mode=stat.S_IFBLK,st_rdev=os.makedev(8,1))):
            with self.assertRaisesRegex(ValueError,"mount source"):
                helper.verify_owned_mounts({"TUXOS_ROOT":"/dev/sda1"},self.work)

    def test_erase_boolean_cannot_authorize_even_on_repeat(self):
        self.calls.side_effect=None
        (self.work/"hash").write_text("0"*64)
        with mock.patch.object(helper,"MEDIA",self.work),mock.patch.object(helper.os,"chdir"), \
                mock.patch.object(helper,"selected_disk",return_value={"path":"/dev/sda"}), \
                mock.patch.object(helper,"confirm",side_effect=PermissionError) as confirm, \
                mock.patch.object(helper,"reserve_disk") as reserve:
            for attempt in ("first","second"):
                work=self.work/attempt
                work.mkdir()
                with self.assertRaises(PermissionError):
                    helper.install(self.request,[],"",work)
            self.assertEqual(confirm.call_count,2)
            reserve.assert_not_called()

    def test_crash_cleanup_skips_foreign_mount(self):
        (self.work/"mounts").write_text('{"root":"8:1","efi":"8:2","home":"8:3"}')
        self.calls.side_effect=lambda *args: {"root":"8:1","efi":"8:2","home":"8:9"}[args[-1].name]
        with mock.patch.object(Path,"is_mount",return_value=True):
            helper.cleanup_mounts(self.work)
        self.assertEqual([c.args[1] for c in self.calls.call_args_list if c.args[0]=="umount"],
                         [self.work/"root/efi",self.work/"root"])

    def test_required_mount_cannot_disappear(self):
        with self.assertRaisesRegex(ValueError,"mount source changed"):
            helper.verify_owned_mounts({},self.work,{"TUXOS_ROOT"})

    def test_loop_medium_is_never_guessed(self):
        self.calls.side_effect=None
        self.calls.return_value="/dev/loop2"
        with mock.patch.object(Path,"is_mount",return_value=True),self.assertRaisesRegex(ValueError,"medium"):
            list(helper.disks([]))

    def test_fd_must_belong_to_current_generation_and_capacity(self):
        import stat
        disk={"id":"vda|8:0|12|serial|999","maj:min":"8:0","size":999}
        device=mock.Mock(st_mode=stat.S_IFBLK,st_rdev=os.makedev(8,0))
        with mock.patch.object(os,"fstat",return_value=device),mock.patch.object(helper,"identity",return_value=disk["id"]), \
                mock.patch.object(helper.fcntl,"ioctl") as ioctl:
            for seq,size in ((13,999),(12,1000)):
                ioctl.side_effect=[value.to_bytes(8,"little") for value in (seq,size)]
                with self.assertRaisesRegex(ValueError,"disk changed"):
                    helper.check_fd(42,disk)

    def test_homed_stop_must_finish_before_unmount(self):
        self.calls.side_effect=[helper.subprocess.CalledProcessError(1,["systemctl"]), "", "active", "", "inactive"]
        with mock.patch.object(helper.time,"sleep"):
            helper.stop_homed()
        self.assertEqual(self.calls.call_count,5)
        self.assertIn("--job-mode=replace-irreversibly",self.calls.call_args_list[0].args)

    def test_homed_stop_fails_closed_after_three_attempts(self):
        self.calls.side_effect=["","active"]*3
        with mock.patch.object(helper.time,"sleep"),self.assertRaisesRegex(RuntimeError,"homed still active"):
            helper.stop_homed()
        self.assertEqual(self.calls.call_count,6)

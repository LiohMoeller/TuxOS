import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import struct
import subprocess
import tarfile
import tempfile
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch
from tests.ipp_evidence import print_documents, wait_for_print_document

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("printer_driverctl", ROOT / "printer-drivers/driverctl.py")
driverctl = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(driverctl)
UI_SPEC=importlib.util.spec_from_file_location("printer_ui",ROOT/"printer-drivers/ui.py")
printer_ui=importlib.util.module_from_spec(UI_SPEC)
UI_SPEC.loader.exec_module(printer_ui)
COORD_SPEC=importlib.util.spec_from_file_location("printer_coordinator",ROOT/"printer-drivers/prepare-coordinator.py")
coordinator=importlib.util.module_from_spec(COORD_SPEC)
COORD_SPEC.loader.exec_module(coordinator)


PAYLOAD = b"#!/bin/sh\nexit 0\n"
FILE = "usr/lib/cups/filter/cmdtocanonij2"
LINK = "usr/lib/libcnnet2.so"
LIB = "usr/lib/libcnnet2.so.1"
ABI = "usr/lib/libcups.so.2"
DATA = b"test-only-fixture"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def fixture():
    return {"id":"canon-ij", "status":"qualified", "qualification_evidence":"fixture only", "cups_model_tokens":["canon-fixture.ppd"],
            "host_files_sha256": {ABI: digest(DATA)},
            "artifacts":[{"sha256":digest(DATA), "package":"cnijfilter2", "version":"6.90-1",
                          "architecture":"amd64", "files": {FILE:{"to":FILE, "mode":0o755, "sha256":digest(PAYLOAD)}}}]}

def archive(entries):
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w") as t:
        for path, data, mode, kind in entries:
            info = tarfile.TarInfo(path)
            info.mode = mode
            if kind == tarfile.REGTYPE:
                info.size = len(data)
                t.addfile(info, io.BytesIO(data))
            else:
                info.type = kind
                if kind in (tarfile.SYMTYPE, tarfile.LNKTYPE):
                    info.linkname = data
                t.addfile(info)
    output.seek(0)
    return output

class Drivers(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.root = Path(self.work.name) / "ext"
        self.host = Path(self.work.name) / "host"
        self.root.mkdir()
        (self.host / "usr/lib").mkdir(parents=True)
        (self.host / ABI).write_bytes(DATA)

    def stage(self, entries, driver=None):
        driver = driver or fixture()
        artifact = driver["artifacts"][0]
        driverctl.qualified(driver)
        return driverctl.stage_payload(archive(entries), artifact, driver, self.root, self.host)

    def test_catalog_no_unqualified_vendor_install(self):
        catalog = driverctl.load_catalog()
        self.assertEqual(set(catalog), {"canon-ij", "brother-dcpj4120dw", "epson-escpr", "epson-escpr2"})
        for key in catalog:
            with self.assertRaises(driverctl.DriverError):
                driverctl.qualified(catalog[key])

    def test_pinned_file_and_mode_only(self):
        self.assertEqual(self.stage([("./"+FILE,PAYLOAD,0o755,tarfile.REGTYPE)]), 1)
        self.assertEqual((self.root/FILE).read_bytes(), PAYLOAD)
        self.assertEqual((self.root/FILE).stat().st_mode & 0o777, 0o755)

    def test_explicit_symlink(self):
        driver = fixture()
        driver["artifacts"][0]["files"].update({
            LINK:{"to":LINK,"type":"symlink","target":"libcnnet2.so.1"},
            LIB:{"to":LIB,"mode":0o644,"sha256":digest(DATA)}
        })
        self.assertEqual(self.stage([(FILE,PAYLOAD,0o755,tarfile.REGTYPE), (LINK,"libcnnet2.so.1",0o777,tarfile.SYMTYPE),
                                     (LIB,DATA,0o644,tarfile.REGTYPE)], driver),3)
        self.assertEqual((self.root/LINK).read_bytes(),DATA)

    def test_reject_malicious_members(self):
        for entry in [
            ("/etc/shadow",DATA,0o644,tarfile.REGTYPE),
            ("../usr/bin/evil",DATA,0o644,tarfile.REGTYPE),
            ("usr/lib/cups/filter/evil",DATA,0o755,tarfile.REGTYPE),
            (FILE,"../../etc/passwd",0o777,tarfile.SYMTYPE),
            (FILE,"usr/bin/sh",0o755,tarfile.LNKTYPE),
            (FILE,PAYLOAD,0o4755,tarfile.REGTYPE),
            (FILE,b"changed",0o755,tarfile.REGTYPE),
        ]:
            with self.subTest(entry=entry), self.assertRaises(driverctl.DriverError):
                self.stage([entry])
        self.assertFalse((self.root/FILE).exists())

    def test_reject_catalog_outside_vendor(self):
        driver = fixture()
        driver["artifacts"][0]["files"][FILE]["to"] = "usr/bin/systemctl"
        with self.assertRaises(driverctl.DriverError):
            driverctl.qualified(driver)

    def test_reject_link_escape_and_cycle(self):
        driver = fixture()
        driver["artifacts"][0]["files"][LINK] = {"to":LINK,"type":"symlink","target":"../../etc/shadow"}
        with self.assertRaises(driverctl.DriverError):
            driverctl.qualified(driver)
        driver["artifacts"][0]["files"][LINK]["target"] = "libcnnet2.so"
        with self.assertRaises(driverctl.DriverError):
            driverctl.qualified(driver)

    def test_reject_overwrite(self):
        base = self.host / FILE
        base.parent.mkdir(parents=True)
        base.write_bytes(DATA)
        with self.assertRaises(driverctl.DriverError):
            self.stage([(FILE,PAYLOAD,0o755,tarfile.REGTYPE)])
        self.assertEqual(base.read_bytes(),DATA)

    def test_reject_duplicate_missing(self):
        with self.assertRaises(driverctl.DriverError):
            self.stage([])
        # Different archive spelling must still detect the duplicate.
        with self.assertRaises(driverctl.DriverError):
            self.stage([(FILE,PAYLOAD,0o755,tarfile.REGTYPE), ("./"+FILE,PAYLOAD,0o755,tarfile.REGTYPE)])

    def test_hash_and_size_gate(self):
        frame = struct.pack(">I",len(DATA)) + DATA
        self.assertEqual(list(driverctl.read_artifacts(io.BytesIO(frame),fixture()))[0][1], DATA)
        for bad in (frame+b"extra", struct.pack(">I", 32*1024*1024+1), frame[:-1], frame[:-1]+b"!"):
            with self.subTest(bad=bad[:18]), self.assertRaises(driverctl.DriverError):
                list(driverctl.read_artifacts(io.BytesIO(bad),fixture()))

    def test_abi_change_fails_closed(self):
        driverctl.verify_abi(fixture(),self.host)
        (self.host / ABI).write_bytes(b"new Debian Sid library")
        with self.assertRaises(driverctl.DriverError):
            driverctl.verify_abi(fixture(),self.host)

    def installed(self):
        work=Path(self.work.name)
        state=work/"state"; runtime=work/"runtime"
        version="20261229142107"
        directory=state/version/"canon-ij"
        directory.mkdir(parents=True); runtime.mkdir()
        driver=fixture()
        (directory/"manifest.json").write_text(json.dumps(driverctl.manifest_for(driver,version)))
        (directory/driverctl.artifact_name(0)).write_bytes(DATA)
        catalog=work/"catalog.json"
        catalog.write_text(json.dumps({"schema":1,"drivers":[driver]}))
        osrelease=work/"os-release"
        osrelease.write_text("ID=tuxos\nVERSION_ID="+version+"\nIMAGE_VERSION="+version+"\n")
        return work,state,runtime,directory,catalog,osrelease,version,driver

    def test_static_dropin_uses_only_qualified_catalog_ids(self):
        driver=fixture()
        native={"id":"free", "status":"native"}
        discovery={"id":"other", "status":"discovery"}
        self.assertEqual(driverctl.static_dropin({"free":native,"other":discovery}),"")
        result=driverctl.static_dropin({"canon-ij":driver,"free":native,"other":discovery})
        self.assertEqual(result,
            "# Generated at image build from the qualified printer catalog.\n"
            "[Service]\nTimeoutStartSec=120s\nExecStartPre=+/usr/bin/python3 -I /usr/lib/tuxos/printer-drivers/prepare-coordinator.py canon-ij\n"
            "ExtensionImages=-/run/tuxos-printer-drivers/tuxos-canon-ij.raw:ro,nosuid,nodev\n")
        self.assertNotIn("/var/",result)
        self.assertNotIn("Wants=",result)
        driver["status"]="withdrawn"
        self.assertEqual(driverctl.static_dropin({"canon-ij":driver}),"")

    def test_host_version_requires_equal_signed_image_identity(self):
        work,state,runtime,directory,catalog,osrelease,version,driver=self.installed()
        self.assertEqual(driverctl.host_version(osrelease),version)
        self.assertEqual(printer_ui.current_version(osrelease),version)
        osrelease.write_text("ID=tuxos\nVERSION_ID="+version+"\nIMAGE_VERSION=20261230142107\n")
        with self.assertRaises(driverctl.DriverError):
            driverctl.host_version(osrelease)
        self.assertIsNone(printer_ui.current_version(osrelease))

    def test_coordinator_clears_each_start_and_rejects_partial_or_stale(self):
        work,state,runtime,directory,catalog,osrelease,version,driver=self.installed()
        image=runtime/"tuxos-canon-ij.raw"
        status=runtime/"status.json"
        calls=[]
        scenario=["success"]
        def control(*args,timeout):
            calls.append((args,timeout))
            if args[0]=="show":
                return "inactive\n"
            if args[0]=="start":
                self.assertFalse(image.exists())
                self.assertFalse(status.exists())
                if scenario[0]=="absent":
                    status.write_text(json.dumps({"schema":1,"host":version,"prepared":[]}))
                    return ""
                image.write_bytes(b"fresh image")
                if scenario[0]=="timeout":
                    raise subprocess.TimeoutExpired("systemctl",timeout)
                wrong_shapes={"array":[], "null":None, "scalar":42, "string":"status"}
                if scenario[0] in wrong_shapes:
                    status.write_text(json.dumps(wrong_shapes[scenario[0]]))
                else:
                    status.write_text(json.dumps({"schema":1,"host":version,
                       "prepared":["canon-ij"] if scenario[0]=="success" else []}))
            return ""
        with patch.object(coordinator,"root_directory",lambda p:None), patch.object(coordinator,"secure_file",lambda p,m:p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=m), patch.object(coordinator,"systemctl",control):
            image.write_bytes(b"stale image");status.write_text("stale")
            coordinator.coordinate(["canon-ij"],runtime,osrelease)
            self.assertEqual(image.read_bytes(),b"fresh image")
            coordinator.coordinate(["canon-ij"],runtime,osrelease)
            self.assertEqual(sum(x[0][0]=="start" for x in calls),2)
            scenario[0]="timeout"
            coordinator.coordinate(["canon-ij"],runtime,osrelease)
            self.assertFalse(image.exists());self.assertFalse(status.exists())
            scenario[0]="partial"
            coordinator.coordinate(["canon-ij"],runtime,osrelease)
            self.assertFalse(image.exists());self.assertFalse(status.exists())
            for wrong_shape in ("array","null","scalar","string"):
                with self.subTest(status_shape=wrong_shape):
                    scenario[0]=wrong_shape
                    coordinator.coordinate(["canon-ij"],runtime,osrelease)
                    self.assertFalse(image.exists())
                    self.assertFalse(status.exists())
            # No local opt-in (or incompatible image) is a successful ordinary
            # CUPS activation with no optional image path.
            scenario[0]="absent"
            coordinator.coordinate(["canon-ij"],runtime,osrelease)
            self.assertFalse(image.exists())
            self.assertEqual(json.loads(status.read_text())["prepared"],[])
        self.assertTrue(all(timeout<=50 for _,timeout in calls))

    def test_coordinator_removes_only_bounded_quiescent_build_leftovers(self):
        work,state,runtime,directory,catalog,osrelease,version,driver=self.installed()
        leftover=runtime/".build-qa"
        leftover.mkdir(mode=0o700)
        protected=work/"outside";protected.write_text("do not remove")
        (leftover/"link").symlink_to(protected)
        (runtime/"not-a-build").mkdir()
        # Mock only UID of the disposable user-owned test directory, never
        # recursive deletion or the path-bound cleanup.
        with patch.object(coordinator,"root_directory",lambda p:None), patch.object(coordinator,"safe_leftover",lambda p:p.is_dir() and not p.is_symlink()):
            # An optional raw symlink is removed as a directory entry, never
            # followed to the protected file.
            (runtime/"tuxos-canon-ij.raw").symlink_to(protected)
            coordinator.clear(runtime)
            self.assertFalse((runtime/"tuxos-canon-ij.raw").is_symlink())
            self.assertFalse(leftover.exists())
            self.assertEqual(protected.read_text(),"do not remove")
            self.assertTrue((runtime/"not-a-build").is_dir())
            (runtime/".build-link").symlink_to(work,target_is_directory=True)
            with self.assertRaisesRegex(RuntimeError,"Unsafe"):
                coordinator.clear(runtime)
            (runtime/".build-link").unlink()
            for n in range(coordinator.MAX_BUILD_DIRS+1):
                (runtime/f".build-{n}").mkdir()
            with self.assertRaisesRegex(RuntimeError,"Cannot safely clean"):
                coordinator.clear(runtime)

    def test_coordinator_fails_start_if_builder_cannot_be_quiesced(self):
        work,state,runtime,directory,catalog,osrelease,version,driver=self.installed()
        with patch.object(coordinator,"systemctl",return_value="activating"):
            with self.assertRaisesRegex(RuntimeError,"Cannot establish"):
                coordinator.coordinate(["canon-ij"],runtime,osrelease)

    def test_prepare_ignores_mutable_image_and_rechecks_exact_archive_every_time(self):
        work,state,runtime,directory,catalog,osrelease,version,driver=self.installed()
        (directory/"tuxos-canon-ij.raw").write_bytes(b"malicious persisted image")
        image=runtime/"tuxos-canon-ij.raw"; image.write_bytes(b"stale runtime image")
        calls=[]
        def build(d,v,artifacts,destination,temporary):
            self.assertEqual(list(artifacts)[0][1],DATA)
            self.assertEqual(v,version)
            destination.write_bytes(b"fresh catalog-bound image")
            calls.append(d["id"])
        with patch.object(driverctl,"safe_state_directory",lambda *a,**k:None), patch.object(driverctl,"secure_file",lambda p:p.is_file() and not p.is_symlink()), patch.object(driverctl,"build_extension",build):
            driverctl.prepare(catalog,state,self.host,osrelease,runtime)
            self.assertEqual(image.read_bytes(),b"fresh catalog-bound image")
            self.assertEqual(calls,["canon-ij"])
            self.assertEqual(json.loads((runtime/"status.json").read_text())["prepared"],["canon-ij"])
            # Tamper cached bytes while retaining the exact signed marker.
            (directory/driverctl.artifact_name(0)).write_bytes(b"forged")
            driverctl.prepare(catalog,state,self.host,osrelease,runtime)
            self.assertFalse(image.exists())
            self.assertEqual(calls,["canon-ij"])
            self.assertEqual(json.loads((runtime/"status.json").read_text())["prepared"],[])
            # Restoring the pinned bytes allows a new image, then withdrawal
            # and version mismatch independently force stale output removal.
            (directory/driverctl.artifact_name(0)).write_bytes(DATA)
            driverctl.prepare(catalog,state,self.host,osrelease,runtime)
            driver["status"]="withdrawn"
            catalog.write_text(json.dumps({"schema":1,"drivers":[driver]}))
            driverctl.prepare(catalog,state,self.host,osrelease,runtime)
            self.assertFalse(image.exists())
            driver["status"]="qualified"
            catalog.write_text(json.dumps({"schema":1,"drivers":[driver]}))
            driverctl.prepare(catalog,state,self.host,osrelease,runtime)
            osrelease.write_text("ID=tuxos\nVERSION_ID=20261230142107\nIMAGE_VERSION=20261230142107\n")
            driverctl.prepare(catalog,state,self.host,osrelease,runtime)
            self.assertFalse(image.exists())

    def test_publish_restores_prior_opt_in_on_invalid_model_or_restart(self):
        work=Path(self.work.name)
        state=work/"state"; state.mkdir()
        target=state/"driver"; target.mkdir(); (target/"old").write_bytes(DATA)
        staging=work/"staging"; staging.mkdir(); (staging/"new").write_bytes(PAYLOAD)
        with patch.object(driverctl,"STATE",state), patch.object(driverctl,"cups_idle"), patch.object(driverctl,"safe_state_directory"), patch.object(driverctl,"reconfigure") as restart, patch.object(driverctl,"verify_visible",side_effect=driverctl.DriverError("model absent")):
            with self.assertRaisesRegex(driverctl.DriverError,"model absent"):
                driverctl.publish(staging,target,fixture())
            self.assertEqual((target/"old").read_bytes(),DATA)
            self.assertFalse((target/"new").exists())
            self.assertEqual(restart.call_count,2)

    def test_remove_unknown_but_strict_local_id_not_installable(self):
        work=Path(self.work.name)
        with patch.object(driverctl,"STATE",work),patch.object(driverctl.os,"geteuid",return_value=0),patch.object(driverctl,"safe_state_directory"),patch.object(driverctl,"remove") as remove:
            driverctl.main(["remove","old-driver"])
            remove.assert_called_once_with({"id":"old-driver"})
            for argv in (["install","old-driver"],["remove","../etc"],["prepare","extra"]):
                with self.assertRaises(driverctl.DriverError):
                    driverctl.main(argv)

    def test_ui_native_guidance_status_and_withdrawn_removal(self):
        catalog=list(driverctl.load_catalog().values())
        by_id={d["id"]:d for d in catalog}
        with patch.object(printer_ui,"language",return_value="en"):
            self.assertIn("Epson ET-2710 Series",printer_ui.driver_guidance(by_id["epson-escpr"]))
            self.assertIn("AirPrint",printer_ui.driver_guidance(by_id["brother-dcpj4120dw"]))
            self.assertNotIn("install",printer_ui.menu_actions(by_id["canon-ij"],set(),False))
            # Old and withdrawn IDs are never allowed to install, but are
            # removable through the fixed helper when available.
            unknown=printer_ui.entries(catalog,{"retired-driver"})[-1]
            self.assertEqual(unknown["status"],"withdrawn")
            self.assertEqual(printer_ui.status_label(unknown,{"retired-driver"},set(),set()),"Disabled / inactive")
            self.assertIn("remove",printer_ui.menu_actions(unknown,{"retired-driver"},True))
            self.assertNotIn("install",printer_ui.menu_actions(unknown,{"retired-driver"},True))
            qualified=fixture()
            self.assertEqual(printer_ui.status_label(qualified,{"canon-ij"},{"canon-ij"},{"canon-fixture.ppd"}),"Active")
            self.assertEqual(printer_ui.status_label(qualified,{"canon-ij"},{"canon-ij"},{"canon-fixture.ppd-extra"}),"Disabled / inactive")
            self.assertIn("remove",printer_ui.menu_actions(by_id["canon-ij"],{"canon-ij"},True))

    def test_ui_no_unattended_vendor_network_and_production_gate(self):
        code=(ROOT/"printer-drivers/ui.py").read_text()
        self.assertIn('driver["status"]!="qualified"',code)
        self.assertIn(r'dialog("--yesno", t[8] + "\n" + t[7]',code)
        self.assertNotIn("curl",code)
        self.assertNotIn("dpkg -i",code)
        self.assertIn("--disable-internal-agent",code)
        config=(ROOT/"scripts/configure").read_text()
        self.assertIn('d["status"] in ("qualified","withdrawn")',config)
        self.assertIn('d["status"] == "qualified"',config)
        self.assertFalse(any(d["status"] in ("qualified","withdrawn") for d in driverctl.load_catalog().values()))

    def test_printer_admin_rule_selects_dynamic_admin_without_granting(self):
        rule=ROOT/"printer-drivers/admin.rules"
        policy=ET.parse(ROOT/"printer-drivers/org.tuxos.printer-drivers.policy")
        action=policy.find("action")
        self.assertEqual(action.attrib["id"],"org.tuxos.printer-drivers.manage")
        self.assertEqual(action.findtext("defaults/allow_active"),"auth_admin")
        self.assertEqual(action.findtext("defaults/allow_inactive"),"no")
        self.assertEqual(action.findtext("defaults/allow_any"),"no")
        # Run the actual JS rule in a minimal polkit harness. Only admin
        # identity selection is provided; any attempt to call addRule fails.
        subprocess.run(["node","-e",r"""
const assert=require("node:assert/strict");
const fs=require("node:fs");
const vm=require("node:vm");
const rules=[];
vm.runInNewContext(fs.readFileSync(process.argv[1],"utf8"),
                   {polkit:{addAdminRule: fn=>rules.push(fn)}});
assert.equal(rules.length,1);
const select=rules[0];
const action=id=>({id});
const subject=(user,admin)=>({user,isInGroup: group=>admin&&group==="sudo"});
const id="org.tuxos.printer-drivers.manage";
assert.equal(JSON.stringify(select(action(id),subject("astronaut",true))),
             '["unix-user:astronaut"]');
assert.equal(select(action(id),subject("ordinary",false)),undefined);
assert.equal(select(action("org.freedesktop.home1.create-home"),subject("astronaut",true)),undefined);
assert.equal(select(action(id+".extra"),subject("astronaut",true)),undefined);
""",str(rule)],check=True)
        config=(ROOT/"scripts/configure").read_text()
        guarded=config.split('d["status"] in ("qualified","withdrawn")',1)[1].split("\nfi",1)[0]
        self.assertIn('printer-drivers/admin.rules',guarded)
        workflow=(ROOT/".github/workflows/preview.yml").read_text()
        qa=(ROOT/"tests/printer-qa-transaction.sh").read_text()
        self.assertIn('printer-drivers/{admin.rules,',workflow)
        self.assertIn('test ! -e /usr/share/polkit-1/rules.d/40-tuxos-printer-admin.rules',qa)
        self.assertIn('"$qa_source/admin.rules"',qa)

    def test_native_lifecycle_requires_independent_prints_and_real_restart(self):
        source=(ROOT/"tests/printer-qa-transaction.sh").read_text()
        auto=source.split("printer_qa_auto_restart() {",1)[1].split("printer_qa_fault() {",1)[0]
        self.assertIn('kill -KILL "$old_pid"',auto)
        self.assertIn("NRestarts",auto)
        self.assertNotIn("systemctl restart cups.service",auto)
        self.assertIn('stat -c %d:%i',auto)
        self.assertIn("printer_qa_print 8633",auto)
        for mode,port in (("missing",8634),("partial",8635),("failure",8636),("timeout",8637)):
            self.assertIn(f"printer_qa_fault {mode} {port}",source)
        self.assertIn("printer_qa_print 8638",source)
        self.assertIn("start operation timed out",source)
        self.assertIn('time.sleep(90)',(ROOT/"tests/printer-qa-failure.py").read_text())
        self.assertIn("TimeoutStartSec=45s",(ROOT/"printer-drivers/tuxos-printer-drivers-prepare.service").read_text())
        host=(ROOT/"tests/boot.py").read_text()
        self.assertIn('extra=wait_for_print_document(spool,30)',host)
        self.assertIn("enumerate(lifecycle_spools.items(),8633)",host)

    def test_native_qa_executable_bind_requires_narrow_safe_flags(self):
        # Exercise the guest's actual mount-option validator with an isolated
        # findmnt/stat harness. No mount or privileged helper is executed.
        fixture=ROOT/"tests/printer-qa-transaction.sh"
        code=r"""
. "$1"
# Use the environment to supply only the mocked findmnt output and uid.
findmnt() { printf '%s\n' "$QA_MOUNT_OPTIONS"; }
stat() { printf '%s\n' "$QA_MOUNT_UID"; }
printer_qa_check_exec_bind /usr/lib/tuxos/printer-drivers
"""
        for options, uid, accepted in (
            ("ro,nosuid,nodev,relatime", "0", True),
            ("ro,nosuid,nodev,noexec", "0", False),
            ("rw,nosuid,nodev", "0", False),
            ("ro,nodev", "0", False),
            ("ro,nosuid", "0", False),
            ("ro,nosuid,nodev", "1000", False),
        ):
            result=subprocess.run(["sh","-c",code,"qa",str(fixture)],
                env={"QA_MOUNT_OPTIONS":options,"QA_MOUNT_UID":uid},capture_output=True)
            self.assertEqual(result.returncode == 0, accepted, (options,uid))
        source=fixture.read_text()
        self.assertIn('test "$denial" = \'Printer driver operation failed: Administrator authorization required\'',source)
        self.assertIn('mount -o remount,bind,ro,nosuid,nodev,exec /usr/lib/tuxos/printer-drivers',source)
        self.assertNotIn('mount -o remount,bind,ro,nosuid,nodev,exec "$qa_generator"',source)
        self.assertIn('render-dropin.py',source)
        self.assertIn('test -f "$home/qa-printer-failed"',source)


class IppEvidence(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.first = self.root / "first"
        self.second = self.root / "second"
        self.first.mkdir()
        self.second.mkdir()
        self.time = 0
        self.on_sleep = lambda: None

    def clock(self):
        return self.time

    def sleep(self, seconds):
        self.time += seconds
        self.on_sleep()

    def wait(self, spool, timeout=3):
        return wait_for_print_document(spool, timeout,clock=self.clock,sleep=self.sleep)

    def test_first_print_does_not_count_as_scoped_print(self):
        (self.first / "1-test_page.pdf").write_bytes(b"%PDF"+b"x"*128)
        self.assertEqual(self.wait(self.first), [("1-test_page.pdf",132)])
        with self.assertRaisesRegex(RuntimeError,"No stable PDF/raster"):
            self.wait(self.second)

    def test_empty_invalid_small_directory_and_symlink_are_not_prints(self):
        (self.second/"small.pdf").write_bytes(b"%PDF")
        (self.second/"invalid.pdf").write_bytes(b"invalid"*100)
        (self.second/"fake-directory.pdf").mkdir()
        (self.first/"first.pdf").write_bytes(b"%PDF"+b"x"*128)
        (self.second/"fake-symlink.pdf").symlink_to(self.first/"first.pdf")
        self.assertEqual(print_documents(self.second),[])
        with self.assertRaises(RuntimeError):
            self.wait(self.second)

    def test_unstable_document_is_not_accepted(self):
        path=self.second/"print.pdf"
        path.write_bytes(b"%PDF"+b"x"*128)
        def grows():
            with path.open("ab") as f: f.write(b"x")
        self.on_sleep=grows
        with self.assertRaises(RuntimeError):
            self.wait(self.second)

    def test_actual_scoped_spool_pdf_or_raster_requires_stable_bytes(self):
        # The second printer may use the same job number and name because it
        # is independent. Only its own actual qualifying bytes can pass.
        (self.first/"1-test_page.pdf").write_bytes(b"%PDF"+b"x"*128)
        (self.second/"1-test_page.pdf").write_bytes(b"%PDF"+b"x"*128)
        (self.second/"2-raster").write_bytes(b"UNIRAST"+b"x"*128)
        self.assertEqual(self.wait(self.second),[("1-test_page.pdf",132),("2-raster",135)])
        self.assertGreaterEqual(self.time,1)

    def test_native_fixture_ports_and_spools_are_distinct(self):
        host=(ROOT/"tests/boot.py").read_text()
        guest=(ROOT/"tests/update").read_text()
        self.assertIn("(8631, printer_spool,",host)
        self.assertIn("(8632, scoped_printer_spool,",host)
        self.assertIn("wait_for_print_document(printer_spool,90)",host)
        self.assertIn("wait_for_print_document(scoped_printer_spool,30)",host)
        self.assertIn("-p TuxOSQA -D TuxOSQA -E -v ipp://10.0.2.2:8631/ipp/print",guest)
        self.assertIn("-p TuxOSQAPrivate -E -v ipp://10.0.2.2:8632/ipp/print",guest)

if __name__ == "__main__":
    unittest.main()

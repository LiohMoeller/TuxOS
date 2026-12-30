import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import struct
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("printer_driverctl", ROOT / "printer-drivers/driverctl.py")
driverctl = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(driverctl)

PAYLOAD = b"#!/bin/sh\nexit 0\n"
FILE = "usr/lib/cups/filter/cmdtocanonij2"
LINK = "usr/lib/libcnnet2.so"
LIB = "usr/lib/libcnnet2.so.1"
ABI = "usr/lib/libcups.so.2"
DATA = b"test-only-fixture"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def fixture():
    return {"id":"canon-ij", "status":"qualified", "qualification_evidence":"fixture only", "cups_model_tokens":["TuxOS fixture"],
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

    def test_generator_scopes_to_cups_and_current_version(self):
        work = Path(self.work.name)
        state = work/"state"
        version = "20261229142107"
        directory = state/version/"canon-ij"
        directory.mkdir(parents=True)
        image = directory/"tuxos-canon-ij.raw"
        image.write_bytes(b"fixture squashfs")
        (directory/"manifest.json").write_text(json.dumps({
            "schema":1,"driver":"canon-ij","host":version,"artifacts":[digest(DATA)],"image_sha256":digest(image.read_bytes())
        }))
        catalog = work/"catalog.json"
        catalog.write_text(json.dumps({"schema":1,"drivers":[fixture()]}))
        osrelease = work/"os-release"
        osrelease.write_text("ID=tuxos\nVERSION_ID="+version+"\n")
        # Unit tests run as non-root; separately exercise actual root ownership in native QA.
        with patch.object(driverctl,"safe_state_directory",lambda *a,**k: None), patch.object(driverctl,"secure_file",lambda p: p.is_file() and not p.is_symlink()):
            dest = work/"generator"
            driverctl.generate(dest,catalog,state,self.host,osrelease)
            result = dest/"cups.service.d/60-tuxos-printer-drivers.conf"
            self.assertEqual(result.read_text(),"[Service]\nExtensionImages=-"+str(image)+":ro,nosuid,nodev\n")
            osrelease.write_text("ID=tuxos\nVERSION_ID=20261230142107\n")
            driverctl.generate(work/"next",catalog,state,self.host,osrelease)
            self.assertFalse((work/"next").exists())
            osrelease.write_text("ID=tuxos\nVERSION_ID="+version+"\n")
            image.write_bytes(b"tampered")
            driverctl.generate(work/"forged",catalog,state,self.host,osrelease)
            self.assertFalse((work/"forged").exists())

    def test_ui_no_unattended_vendor_network(self):
        code=(ROOT/"printer-drivers/ui.py").read_text()
        self.assertIn("driver[\"status\"] != \"qualified\"", code)
        self.assertIn('dialog("--yesno", t[8] + "\\n" + t[7]',code)
        self.assertNotIn("curl",code)
        self.assertNotIn("dpkg -i",code)
        self.assertIn("--disable-internal-agent",code)

if __name__ == "__main__":
    unittest.main()

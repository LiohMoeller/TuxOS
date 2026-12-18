import copy
import unittest
from pathlib import Path
from installer.model import eligible,plan,definitions,minimum,validate,REGIONS,LAYOUTS,MIB,CATALOG_COLUMNS,LANGUAGES

class Storage(unittest.TestCase):
    def setUp(self):
        self.layout=plan(3*1024*MIB,32*MIB,"20261216091500")
        self.disk={"type":"disk","path":"/dev/nvme0n1","tran":"nvme","size":64*1024*MIB,"ro":False,"rm":False,
                   "mountpoints":[None],"maj:min":"259:0","children":[{"type":"part","mountpoints":[None],"maj:min":"259:1"}]}

    def ok(self,d,busy=()):
        return eligible(d,minimum(self.layout),busy)

    def test_excludes_origin_and_mounts(self):
        self.assertTrue(self.ok(self.disk))
        for device in ["259:0","259:1"]:
            self.assertFalse(self.ok(self.disk,{device}))
        for prop,value in [("rm",True),("ro",True),("size",minimum(self.layout)-1),("path","/dev/loop0")]:
            self.assertFalse(self.ok(dict(self.disk,**{prop:value})))
        self.assertTrue(self.ok(dict(self.disk,tran="usb")))
        for change in [dict(mountpoints=["/"]),dict(type="raid"),dict(children=[{"type":"crypt"}])]:
            d=copy.deepcopy(self.disk)
            d["children"][0].update(change)
            self.assertFalse(self.ok(d))

    def test_revalidation_allows_only_installer_owned_mounts(self):
        disk = copy.deepcopy(self.disk)
        disk["children"][0]["mountpoints"] = ["/run/tuxos-install/root"]
        self.assertFalse(self.ok(disk))
        self.assertTrue(eligible(disk, minimum(self.layout), (),
                                 {"/run/tuxos-install/root"}))
        self.assertFalse(eligible(disk, minimum(self.layout), (),
                                  {"/run/tuxos-install/other"}))
        disk["children"][0]["mountpoints"] = ["/run/tuxos-install/root", "/mnt/unexpected"]
        self.assertFalse(eligible(disk, minimum(self.layout), (),
                                  {"/run/tuxos-install/root"}))

    def test_common_physical_and_virtual_disk_buses(self):
        cases = [
            ("/dev/sda", "sata"),
            ("/dev/sdb", "ata"),
            ("/dev/vda", "virtio"),
            ("/dev/nvme0n1", "nvme"),
            ("/dev/mmcblk0", "mmc"),
            ("/dev/sda", "sas"),
            ("/dev/nvme0n1", "pcie"),
        ]
        for path, transport in cases:
            with self.subTest(path=path, transport=transport):
                disk = copy.deepcopy(self.disk)
                disk["path"] = path
                disk["tran"] = transport
                self.assertTrue(self.ok(disk))
        usb = copy.deepcopy(self.disk)
        usb["path"] = "/dev/sda"
        usb["tran"] = "usb"
        usb["rm"] = True
        self.assertTrue(self.ok(usb))
        self.assertFalse(self.ok(usb, {"259:0"}))
        removable_sata = copy.deepcopy(self.disk)
        removable_sata["path"] = "/dev/sda"
        removable_sata["tran"] = "sata"
        removable_sata["rm"] = True
        self.assertFalse(self.ok(removable_sata))
        removable_mmc = copy.deepcopy(self.disk)
        removable_mmc["path"] = "/dev/mmcblk0"
        removable_mmc["tran"] = "mmc"
        removable_mmc["rm"] = True
        self.assertTrue(self.ok(removable_mmc))

    def test_partitions_grow(self):
        bigger=plan(5*1024*MIB,210*MIB,"20261216101500")
        for i in (1,2):
            self.assertGreater(bigger[i][2],self.layout[i][2])
            self.assertEqual(bigger[i][2],bigger[i+2][2])
        self.assertGreaterEqual(bigger[1][2],7*1024)
        self.assertIsNone(bigger[-1][3])
        self.assertEqual(len(dict(definitions(bigger))),7)

    def test_input(self):
        from secrets import token_urlsafe
        req=dict(erase=True,disk="x",zone="Europe/Zurich",user="testuser",name="Test",host="tuxos",password=token_urlsafe(20),region="de_CH",layout="ch")
        for locale in REGIONS:
            validate(dict(req,region=locale),{"Europe/Zurich"})
        for k,v in dict(user="root",name="a\nb",host="--help",password="x"*20,region="../",layout="ch;ls",erase=1,zone="../etc").items():
            with self.subTest(k=k), self.assertRaises(ValueError):
                validate(dict(req,**{k:v}),{"Europe/Zurich"})

    def test_catalog(self):
        rows=Path("installer/strings").read_text().splitlines()
        self.assertEqual(len(rows),len(LANGUAGES))
        for row in rows:
            self.assertEqual(len(row.split("|")),CATALOG_COLUMNS)
            self.assertTrue(all(row.split("|")))

    def test_vm_probe_forwards_wizard_events(self):
        import subprocess
        probe=Path("installer/probe").read_text()
        # Exercise the real shell case statement used on the live VM.
        dispatch=probe[probe.index('case "$state" in'):probe.index("esac",probe.index('case "$state" in'))+4]
        for marker in ("WIZARD","LANG0","KEYBOARD","REGION","DRIVE","ACCOUNT","CONFIRM","STEP1","INSTALLED"):
            with self.subTest(marker=marker):
                output=subprocess.check_output(["/bin/sh","-c",'state="$1"; '+dispatch,"probe-test",marker],text=True)
                self.assertEqual(output,"QA_"+marker+"\n")
        self.assertEqual(subprocess.check_output(["/bin/sh","-c",'state="$1"; '+dispatch,"probe-test","UNEXPECTED"],text=True),"")

"""Read-only inventory: tests use disposable synthetic sysfs, no host mutation."""
from pathlib import Path
import importlib.util
import json
import re
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("hardwaredrivers", ROOT/"hardware-kcm/hardwaredrivers.py")
hw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hw)

class HardwareTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.sys = Path(self.tmp.name)/"sys"
        self.proc = Path(self.tmp.name)/"proc"
        self.proc.mkdir()
        (self.proc/"cmdline").write_text("boot=live")
        self.virt = "none"
        self.queues = ""
        self.queue_rc = 0
        self.virt_error = False
        self.commands = []
    def command(self, args):
        self.commands.append(args)
        if args[0].endswith("systemd-detect-virt"):
            if self.virt_error: return -1, ""
            return (1 if self.virt == "none" else 0, self.virt+"\n")
        if args[0].endswith("lpstat"):
            return self.queue_rc,self.queues
        if args[0].endswith("udevadm"):
            return 0,"ID_VENDOR_FROM_DATABASE=Test Vendor\nID_MODEL_FROM_DATABASE=Detected Device\n"
        self.fail(f"Unexpected command {args[0]}")
    def pci(self, address, vendor, device, klass, driver=""):
        p = self.sys/"bus/pci/devices"/address
        p.mkdir(parents=True)
        for k,v in (("vendor","0x"+vendor),("device","0x"+device),("class",klass)):
            (p/k).write_text(v)
        if driver:
            (p/"driver").symlink_to(self.sys/"bus/pci/drivers"/driver)
        return p
    def inventory(self):
        return hw.inventory(self.sys,self.proc,self.command)
    def test_empty_categories_and_live_mode(self):
        d=self.inventory()
        self.assertEqual(d["schema"],1)
        self.assertTrue(d["live"])
        self.assertEqual(d["categories"], {x:[] for x in hw.BUCKETS})
    def test_native_nvidia_exact_id_only(self):
        self.pci("a","10de","1b80","0x030000","nouveau")
        self.pci("b","10de","ffff","0x030000","nouveau")
        a,b=self.inventory()["categories"]["graphics"]
        self.assertEqual((a["driver"],a["alternative"]),("nouveau","nvidia"))
        self.assertEqual(b["alternative"],"")
    def test_unknown_virtualization_never_suggests_nvidia(self):
        self.virt_error=True
        self.pci("a","10de","1b80","0x030000","nouveau")
        self.assertEqual(self.inventory()["categories"]["graphics"][0]["alternative"],"")
    def test_virtualbox_no_host_nvidia_claim(self):
        self.virt="oracle"
        self.pci("a","80ee","beef","0x030000","vboxvideo")
        self.pci("b","10de","1b80","0x030000","nouveau")
        (self.sys/"module/vboxguest").mkdir(parents=True)
        d=self.inventory()["categories"]
        self.assertEqual(d["virtual"][0]["driver"],"vboxguest")
        self.assertTrue(all(not x["alternative"] for x in d["graphics"]))
    def test_broadcom_exact_wlan_not_ethernet(self):
        self.pci("a","14e4","43a0","0x028000","b43")
        self.pci("b","14e4","4401","0x020000","b44")
        self.pci("c","14e4","43ba","0x028000","brcmfmac")
        a,b,c=self.inventory()["categories"]["network"]
        self.assertEqual(a["alternative"],"wl")
        self.assertEqual((b["driver"],b["alternative"]),("b44",""))
        self.assertEqual(c["alternative"],"")
    def test_actual_queue_names_only_no_claim_of_driver_or_physical_device(self):
        self.queues="printer TestQueue is idle. enabled since now\n"
        d=self.inventory()["categories"]["printers"][0]
        self.assertEqual((d["name"],d["driver"],d["status"]),("TestQueue","","configured"))
    def test_query_error_not_empty_success(self):
        self.queue_rc=1
        self.assertFalse(self.inventory()["printer_scan_ok"])
    def test_usb_printer_and_bluetooth_not_camera(self):
        for name,cls,sub in (("1-1:1.0","07","01"),("1-2:1.0","06","01"),("1-3:1.0","e0","01")):
            p=self.sys/"bus/usb/devices"/name
            p.mkdir(parents=True)
            (p/"bInterfaceClass").write_text(cls)
            (p/"bInterfaceSubClass").write_text(sub)
        d=self.inventory()["categories"]
        self.assertEqual(len(d["printers"]),1)
        self.assertEqual(len(d["network"]),1)
    def test_all_locales_complete_and_no_activation_action(self):
        ui=(ROOT/"hardware-kcm/ui/main.qml").read_text()
        keys=set(re.findall(r'tr\("([^"]+)"\)',ui))
        for loc in ("de","fr","it","es","nl","pt_BR","ja"):
            po=(ROOT/"hardware-kcm/po"/loc/"kcm_tuxos_hardwaredrivers.po").read_text()
            translated={json.loads(s) for s in re.findall(r'^msgid (".*")$',po,re.M)}-{""}
            self.assertEqual(keys,translated)
        cpp=(ROOT/"hardware-kcm/hardware.cpp").read_text()
        self.assertNotIn("pkexec",cpp)
        self.assertNotIn("apt-get",cpp)
        self.assertNotIn("mokutil",cpp)
        self.assertEqual(json.loads((ROOT/"hardware-kcm/kcm_tuxos_hardwaredrivers.json").read_text())["X-KDE-System-Settings-Parent-Category"],"hardware")

if __name__=="__main__":
    unittest.main()

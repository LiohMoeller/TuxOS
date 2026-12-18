from pathlib import Path
import unittest


class SingleConfirmationFlow(unittest.TestCase):
    def test_qemu_guest_driver_uses_single_install_action(self):
        guest = Path("tests/guest.py").read_text()
        self.assertNotIn('obj("erase")', guest)
        self.assertIn('if window.property("pageNo")==5:', guest)
        self.assertIn("            next_page()", guest)

    def test_qemu_boot_does_not_toggle_removed_checkbox(self):
        boot = Path("tests/boot.py").read_text()
        self.assertNotIn('press("spc")', boot)
        self.assertIn('press("f8")', boot)

    def test_qemu_uses_same_install_flow_for_all_disk_controllers(self):
        boot = Path("tests/boot.py").read_text()
        for bus in ("virtio", "sata", "nvme"):
            self.assertIn('disk_bus == "' + bus + '"', boot)
        update = Path("tests/update").read_text()
        self.assertIn('TUXOSUPDATE', update)
        self.assertIn('lsblk -dnpo PATH,SERIAL', update)


if __name__ == "__main__":
    unittest.main()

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


if __name__ == "__main__":
    unittest.main()

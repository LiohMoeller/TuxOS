import errno
from unittest import TestCase, mock
from installer import confirmation as vt

class Console(TestCase):
    def test_busy_buffer_retried_after_close(self):
        with mock.patch.object(vt.fcntl,"ioctl",side_effect=[OSError(errno.EBUSY,"busy"),0]) as ioctl:
            vt.release_console(42)
            self.assertEqual(ioctl.call_args_list,[mock.call(42,0x5608,9)]*2)

    def test_real_console_errors_propagate(self):
        with mock.patch.object(vt.fcntl,"ioctl",side_effect=OSError(errno.EIO,"io")):
            with self.assertRaises(OSError):
                vt.release_console(42)

    def test_approval_is_only_explicit_success_on_trusted_vt(self):
        for code, terminal in ((0,9),(1,9),(-9,9),(42,7),(42,0)):
            self.assertFalse(vt.consent_valid(code, terminal))
        self.assertTrue(vt.consent_valid(42,9))

    def test_all_languages_have_disk_metadata_and_warning(self):
        disk = {"path":"/dev/sdb","size":64*2**30,"vendor":"Acme","model":"Disk\u202e\n",
                "tran":"usb"}
        for language in range(8):
            data = vt.presentation(disk, language)
            self.assertIn("/dev/sdb", data["target"])
            self.assertIn("64.0 GiB", data["target"])
            self.assertIn("Acme Disk", data["target"])
            self.assertNotIn("‮", data["target"])
            self.assertIn("/dev/sdb", data["warning"])
            self.assertTrue(data["erase"] and data["cancel"])

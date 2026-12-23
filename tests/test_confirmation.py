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

    def test_renderer_exit_uses_independent_console_and_fresh_restore_fd(self):
        import struct
        from types import SimpleNamespace
        console = mock.MagicMock()
        console.__enter__.return_value = console
        calls = []
        state = struct.pack("HHH", 1, 0, 0)
        def ioctl(fd, op, arg):
            calls.append(("ioctl", fd, op, arg))
            if op == vt.VT_GETSTATE:
                # The renderer descriptor is deliberately unusable after exit.
                self.assertIs(fd, console)
                return state
            self.assertNotEqual(fd, 9)
            return 0
        disk = {"path":"/dev/sda","size":64*2**30,"vendor":"QEMU","model":"disk"}
        with mock.patch("builtins.open", return_value=console), \
             mock.patch.object(vt.os,"open",side_effect=[9,10]), \
             mock.patch.object(vt.os,"fstat",return_value=SimpleNamespace(st_uid=0,st_rdev=123)), \
             mock.patch.object(vt.os,"close",side_effect=lambda fd:calls.append(("close",fd))), \
             mock.patch.object(vt.termios,"tcgetattr",return_value=["original"]), \
             mock.patch.object(vt.termios,"tcsetattr",side_effect=lambda fd,*args:calls.append(("termios",fd))), \
             mock.patch.object(vt.fcntl,"ioctl",side_effect=ioctl), \
             mock.patch.object(vt,"graphical_confirmation") as renderer, \
             mock.patch.object(vt.time,"sleep"):
            vt.confirm(disk,1)
        renderer.assert_called_once_with(console,9,vt.presentation(disk,1))
        self.assertLess(calls.index(("close",9)),calls.index(("ioctl",10,0x4B3A,0)))
        self.assertIn(("termios",10), calls)
        self.assertLess(calls.index(("close",10)),calls.index(("ioctl",console,vt.VT_ACTIVATE,1)))

    def test_reopen_retries_hangup_and_rejects_changed_device(self):
        from types import SimpleNamespace
        with mock.patch.object(vt.os,"open",side_effect=[OSError(errno.EIO,"hung up"),10]), \
             mock.patch.object(vt.os,"fstat",return_value=SimpleNamespace(st_uid=0,st_rdev=999)), \
             mock.patch.object(vt.os,"close") as close, \
             mock.patch.object(vt.time,"sleep"):
            with self.assertRaises(PermissionError):
                vt.reopen_vt("/dev/tty9",123)
        close.assert_called_once_with(10)

    def test_non_successful_renderer_never_approves_even_on_correct_vt(self):
        from types import SimpleNamespace
        with mock.patch.object(vt.subprocess,"run",return_value=SimpleNamespace(returncode=1)), \
             mock.patch.object(vt,"active",return_value=9), \
             mock.patch.object(vt.tempfile,"TemporaryDirectory") as tmp:
            tmp.return_value.__enter__.return_value = "/run/private"
            with self.assertRaisesRegex(PermissionError,"cancelled"):
                vt.graphical_confirmation(1,9,{})

    def test_no_virtio_model_uses_real_device_identity(self):
        self.assertIn("VirtIO vda", vt.presentation({"path":"/dev/vda", "size":64*2**30},1)["target"])

    def test_virtio_vendor_id_is_preserved_with_transport(self):
        self.assertIn("VirtIO 0x1af4", vt.presentation(
            {"path":"/dev/vda", "size":64*2**30, "vendor":"0x1af4"}, 1)["target"])

    def test_success_checks_independent_foreground_console(self):
        from types import SimpleNamespace
        with mock.patch.object(vt.subprocess,"run",return_value=SimpleNamespace(returncode=42)), \
             mock.patch.object(vt,"active",return_value=9) as active, \
             mock.patch.object(vt.tempfile,"TemporaryDirectory") as tmp:
            tmp.return_value.__enter__.return_value = "/run/private"
            vt.graphical_confirmation(1,9,{})
        active.assert_called_once_with(1)

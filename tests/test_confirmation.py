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

"""One physical confirmation on a root-owned Linux VT, independent of stdin."""
import errno
import time
import fcntl
import os
import json
from contextlib import contextmanager
import subprocess
import tempfile
import struct
import termios
from pathlib import Path

VT_GETSTATE, VT_ACTIVATE, VT_WAITACTIVE = 0x5603, 0x5606, 0x5607
VT = 9

def active(fd):
    return struct.unpack("HHH", fcntl.ioctl(fd, VT_GETSTATE, bytes(6)))[0]

def release_console(console):
    # tty_release() may still be completing asynchronously after the last close.
    # VT_DISALLOCATE only frees the screen buffer, never grants authorization.
    for delay in (0, .02, .05, .1, .2):
        time.sleep(delay)
        try:
            fcntl.ioctl(console, 0x5608, VT)
            return
        except OSError as exc:
            if exc.errno != errno.EBUSY:
                raise
    # Already blanked, restored and closed. Never evict another console user.

def presentation(target, language, wifi=None):
    words = (Path(__file__).with_name("strings").read_text().splitlines()[language]).split("|")
    # Never show control characters or bidi overrides from device metadata.
    model = " ".join((target.get(k) or "").strip() for k in ("vendor","model"))
    model = "".join(c if " " <= c <= "~" else "?" for c in model)[:60].strip()
    # VirtIO and some other block devices expose no manufacturer/model.
    # Show the actual device identity rather than inventing a model name.
    name = Path(target["path"]).name
    if name.startswith("vd"):
        # lsblk may report a PCI vendor ID rather than a manufacturer/model.
        # Keep the actual raw metadata and identify the VirtIO block device.
        model = "VirtIO " + (model or name)
    elif not model:
        model = name
    label = f"{target['path']}  {target['size']/2**30:.1f} GiB  {model}"
    if target.get("tran") == "usb":
        label = words[59] + "  " + label
    data = dict(target=label, warning=words[54].replace("%1",target["path"]),
                erase=words[55], cancel=words[39])
    if wifi is not None:
        if wifi not in ("available","unavailable"):
            raise ValueError("Wi-Fi confirmation")
        data["wifi"] = words[96 if wifi=="available" else 97]
    return data


def consent_valid(returncode, vt):
    return returncode == 42 and vt == VT


@contextmanager
def console_stage(stage):
    try:
        yield
    except OSError as exc:
        exc.console_stage = stage
        raise


def graphical_confirmation(console, fd, data):
    # Child gets a new controlling terminal and direct Qt KMS/input, never
    # DISPLAY, WAYLAND_DISPLAY, XAUTHORITY or a user-owned runtime directory.
    def acquire_tty():
        os.setsid()
        fcntl.ioctl(fd, termios.TIOCSCTTY, 0)

    with tempfile.TemporaryDirectory(prefix="tuxos-confirm-", dir="/run") as runtime:
        env = dict(PATH="/usr/bin:/bin", LANG="C.UTF-8", HOME=runtime,
                   XDG_RUNTIME_DIR=runtime, QT_QPA_PLATFORM="eglfs",
                   QT_QPA_EGLFS_INTEGRATION="eglfs_kms")
        try:
            result = subprocess.run(
                ["/usr/bin/python3", "-I", str(Path(__file__).with_name("confirmation-ui.py")),
                 json.dumps(data, ensure_ascii=False)],
                env=env, stdin=fd, pass_fds=(fd,), preexec_fn=acquire_tty,
                timeout=125, check=False)
        except subprocess.TimeoutExpired as exc:
            raise PermissionError("cancelled") from exc
    # The renderer owns a controlling terminal. Linux hangs up its VT file
    # descriptions on session-leader exit. Query the previous VT's independent
    # console descriptor instead of a potentially hung-up renderer descriptor.
    if not consent_valid(result.returncode, active(console)):
        raise PermissionError("cancelled")


def reopen_vt(path, device):
    # Closing the session leader may asynchronously hang up all previous
    # open descriptions of its tty. Restore using a newly opened description.
    for delay in (0, .02, .05, .1, .2):
        time.sleep(delay)
        try:
            fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NOFOLLOW)
        except OSError as exc:
            if exc.errno not in (errno.EIO, errno.EBUSY):
                raise
            last = exc
            continue
        try:
            metadata = os.fstat(fd)
            if metadata.st_uid != 0 or metadata.st_rdev != device:
                raise PermissionError("console changed")
        except BaseException:
            os.close(fd)
            raise
        return fd
    raise last


def confirm(target, language, wifi=None):
    data = presentation(target, language, wifi)
    path = f"/dev/tty{VT}"
    with open("/dev/tty0", "rb", buffering=0) as console:
        # Keep this descriptor on the original console throughout the
        # renderer's separate session and its possible terminal hangup.
        with console_stage("initial-vt"):
            state = struct.unpack("HHH", fcntl.ioctl(console, VT_GETSTATE, bytes(6)))
            if state[2] & (1 << VT):
                raise PermissionError("console occupied")
            fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NOFOLLOW)
        try:
            with console_stage("prepare-vt"):
                previous = active(console)
                metadata = os.fstat(fd)
                if previous == VT or metadata.st_uid != 0:
                    raise PermissionError("console unavailable")
                attrs = termios.tcgetattr(fd)
            try:
                with console_stage("activate-vt"):
                    fcntl.ioctl(console, VT_ACTIVATE, VT)
                    fcntl.ioctl(console, VT_WAITACTIVE, VT)
                with console_stage("render-or-consent"):
                    graphical_confirmation(console, fd, data)
            finally:
                # A child which becomes a session leader can hang up the old
                # descriptor when it exits, even after a genuine mouse click.
                # Close it and reopen for the text-mode/termios restoration.
                os.close(fd)
                fd = -1
                try:
                    with console_stage("restore-vt"):
                        restore = reopen_vt(path, metadata.st_rdev)
                        try:
                            fcntl.ioctl(restore, 0x4B3A, 0)  # KDSETMODE / KD_TEXT
                            termios.tcsetattr(restore, termios.TCSAFLUSH, attrs)
                        finally:
                            os.close(restore)
                finally:
                    with console_stage("return-vt"):
                        fcntl.ioctl(console, VT_ACTIVATE, previous)
                        fcntl.ioctl(console, VT_WAITACTIVE, previous)
                    with console_stage("release-vt"):
                        release_console(console)
        finally:
            if fd >= 0:
                os.close(fd)

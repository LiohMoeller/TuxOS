"""One physical confirmation on a root-owned Linux VT, independent of stdin."""
import errno
import time
import fcntl
import os
import json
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

def presentation(target, language):
    words = (Path(__file__).with_name("strings").read_text().splitlines()[language]).split("|")
    # Never show control characters or bidi overrides from device metadata.
    model = " ".join((target.get(k) or "").strip() for k in ("vendor","model"))
    model = "".join(c if " " <= c <= "~" else "?" for c in model)[:60].strip()
    label = f"{target['path']}  {target['size']/2**30:.1f} GiB  {model}"
    if target.get("tran") == "usb":
        label = words[59] + "  " + label
    return dict(target=label, warning=words[54].replace("%1",target["path"]),
                erase=words[55], cancel=words[39])


def consent_valid(returncode, vt):
    return returncode == 42 and vt == VT


def graphical_confirmation(fd, data):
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
    if not consent_valid(result.returncode, active(fd)):
        raise PermissionError("cancelled")


def confirm(target, language):
    data = presentation(target, language)
    with open("/dev/tty0", "rb", buffering=0) as console:
        state = struct.unpack("HHH", fcntl.ioctl(console, VT_GETSTATE, bytes(6)))
        if state[2] & (1 << VT):
            raise PermissionError("console occupied")
    fd = os.open(f"/dev/tty{VT}", os.O_RDWR | os.O_NOCTTY | os.O_NOFOLLOW)
    try:
        previous = active(fd)
        if previous == VT or os.fstat(fd).st_uid != 0:
            raise PermissionError("console unavailable")
        attrs = termios.tcgetattr(fd)
        try:
            fcntl.ioctl(fd, VT_ACTIVATE, VT)
            fcntl.ioctl(fd, VT_WAITACTIVE, VT)
            graphical_confirmation(fd, data)
        finally:
            # Restore text mode and the previous VT also on renderer failure.
            try:
                fcntl.ioctl(fd, 0x4B3A, 0)  # KDSETMODE / KD_TEXT
                termios.tcsetattr(fd, termios.TCSAFLUSH, attrs)
            finally:
                fcntl.ioctl(fd, VT_ACTIVATE, previous)
                fcntl.ioctl(fd, VT_WAITACTIVE, previous)
    finally:
        os.close(fd)
        with open("/dev/tty0", "rb", buffering=0) as console:
            release_console(console)

"""One physical confirmation on a root-owned Linux VT, independent of stdin."""
import errno
import time
import fcntl
import os
import select
import struct
import termios
import tty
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

def confirm(target, language):
    words = (Path(__file__).with_name("strings").read_text().splitlines()[language]).split("|")
    # Never send terminal escapes, bidi overrides or line breaks from device metadata.
    model = " ".join((target.get(k) or "").strip() for k in ("vendor","model"))
    model = "".join(c if " " <= c <= "~" else "?" for c in model)[:60].strip()
    label = f"{target['path']}  {target['size']/2**30:.1f} GiB  {model}"
    # Linux console fonts lack Japanese glyphs. Keep a readable fallback.
    if language == 7:
        words = Path(__file__).with_name("strings").read_text().splitlines()[1].split("|")
    if target.get("tran") == "usb":
        label = words[59] + "  " + label
    prompt = "\033[2J\033[H\r\n  TuxOS\r\n\r\n  " + label + "\r\n\r\n  "
    prompt += words[54].replace("%1",target["path"]) + "\r\n\r\n  F12   " + words[55] + "\r\n  Esc   " + words[39]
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
            tty.setraw(fd)
            fcntl.ioctl(fd, VT_ACTIVATE, VT)
            fcntl.ioctl(fd, VT_WAITACTIVE, VT)
            os.write(fd, prompt.encode())
            termios.tcflush(fd, termios.TCIFLUSH)
            print("confirm", flush=True)
            if not select.select([fd], [], [], 120)[0] or os.read(fd, 32) != b"\x1b[24~" or active(fd) != VT:
                raise PermissionError("cancelled")
        finally:
            termios.tcsetattr(fd, termios.TCSAFLUSH, attrs)
            os.write(fd, b"\033[2J\033[H")
            fcntl.ioctl(fd, VT_ACTIVATE, previous)
            fcntl.ioctl(fd, VT_WAITACTIVE, previous)
    finally:
        os.close(fd)
        with open("/dev/tty0", "rb", buffering=0) as console:
            release_console(console)

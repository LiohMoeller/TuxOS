"""Only executed from the isolated test-update disk, never shipped in /usr."""
import json
import os
import pty
import select
import signal
import termios
import time
import tempfile
from pathlib import Path
import shutil
import subprocess
import dbus

assert Path("/sys/class/dmi/id/product_name").read_text().strip() == "TUXOS-CI"
port = Path("/dev/virtio-ports/org.tuxos.kcm-qa")
assert port.exists()
inbox = Path("/var/lib/tuxos/inbox")
# Debian's initramfs can mount /run with noexec; keep the QA executable on
# the installed writable root filesystem, in a fresh root-owned directory.
# The isolated update disk remains noexec and no installed policy is changed.
probe_dir = Path(tempfile.mkdtemp(prefix="qa-kcm-", dir="/var/lib/tuxos"))
probe_dir.chmod(0o755)
probe = probe_dir / "lifecycle"
shutil.copyfile(inbox / "kcm-lifecycle", probe)
probe.chmod(0o755)
uid = subprocess.check_output(["id", "-u", "astronaut"], text=True).strip()
user_session = ["runuser", "-u", "astronaut", "--", "env",
                f"XDG_RUNTIME_DIR=/run/user/{uid}",
                f"DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/{uid}/bus"]
# The QEMU host uses random disposable credentials sent over a dedicated socket.
# No credentials are passed as arguments, environment, disk files or log text.
with port.open("rb", buffering=0) as channel:
    print("QA_KCM_CREDENTIAL_CHANNEL", flush=True)
    values = [channel.readline(256).rstrip(b"\n") for _ in range(3)]
assert all(values) and len(values[1]) >= 24 and len(values[2]) >= 24
assert values[1] != values[2]
print("QA_KCM_CREDENTIALS_RECEIVED", flush=True)
def probe_run(label, args, data=None):
    unit = "qa-kcm-" + label
    try:
        subprocess.run(user_session + ["systemd-run", "--user", "--wait", "--pipe",
                       "--collect", "--unit=" + unit, str(probe), *args],
                       input=data, check=True, timeout=650)
    except subprocess.CalledProcessError:
        # Report execution diagnostics without the disposable credentials.
        subprocess.run(["findmnt", "-rn", "-T", str(probe), "-o", "TARGET,OPTIONS"], check=False)
        subprocess.run(user_session + ["test", "-x", str(probe)], check=False)
        subprocess.run(["journalctl", "-b", "_SYSTEMD_USER_UNIT=" + unit + ".service",
                        "--no-pager", "-n", "20"], check=False)
        # The daemon's operation errors are essential to diagnose a failed
        # lifecycle. Keep them confined to this disposable guest; omit records
        # and redact every test credential before emitting bounded messages.
        journal = subprocess.run(["journalctl", "-b", "-u", "systemd-homed.service",
                                  "--no-pager", "-o", "cat", "-n", "60"],
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False)
        for line in journal.stdout.splitlines():
            if any(key in line.lower() for key in (b"secret", b"hashedpassword", b'password":', b'{"')):
                continue
            for value in values:
                if value:
                    line = line.replace(value, b"[redacted]")
            print("QA_HOMED_DIAGNOSTIC", line[:400].decode("utf-8", errors="replace"), flush=True)
        raise

def secret(value):
    # AuthenticateHome/ActivateHome consume the inner secret object,
    # not an entire user record (homed wraps it itself).
    return json.dumps({"password": [value.decode("ascii")]})

def pam_login(password):
    # Start su as the logged-in, non-root administrator. This is real PAM
    # authentication and session setup, not root's passwordless runuser.
    pid, terminal = pty.fork()
    if pid == 0:
        os.execvp("runuser", ["runuser", "-u", "astronaut", "--",
                             "env", "LC_ALL=C", "su", "-", "kcmtest", "-c",
                             'test "$(id -un)" = kcmtest && mountpoint -q "$HOME" && touch "$HOME/.qa-kcm-login"'])
    deadline = time.monotonic() + 180
    sent = False
    pending = b""
    try:
        while time.monotonic() < deadline:
            done, status = os.waitpid(pid, os.WNOHANG)
            if done:
                assert sent and os.waitstatus_to_exitcode(status) == 0
                return
            if select.select([terminal], [], [], 0.5)[0]:
                try:
                    pending = (pending + os.read(terminal, 4096))[-8192:]
                except OSError:
                    # PTY can close just before the child exits.
                    time.sleep(0.1)
            if not sent and b"Password:" in pending and not termios.tcgetattr(terminal)[3] & termios.ECHO:
                os.write(terminal, password + b"\n")
                sent = True
        raise TimeoutError("PAM login did not finish")
    finally:
        os.close(terminal)
        try:
            if os.waitpid(pid, os.WNOHANG)[0] == 0:
                os.killpg(pid, signal.SIGKILL)
                os.waitpid(pid, 0)
        except (ChildProcessError, ProcessLookupError):
            pass

def wait_home_inactive(name):
    # An unmounted path does not mean the home operation has finished.
    # homed can still be deactivating/committing the encrypted image after
    # PAM closes. Wait for its authoritative state as well as the mount.
    previous = None
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        states = {str(row[0]): str(row[2]) for row in home.ListHomes(timeout=5)}
        state = states.get(name)
        mounted = os.path.ismount("/home/" + name)
        if (state, mounted) != previous:
            print("QA_HOME_STATE", name, state, "mounted=" + str(mounted), flush=True)
            previous = (state, mounted)
        if state == "inactive" and not mounted:
            return
        time.sleep(1)
    raise RuntimeError("Home did not become inactive: " + name)

def activate_after_logout(name, value):
    # A legitimate race can also begin between the state observation and
    # this D-Bus call (e.g. background PAM cleanup). Retry only the exact
    # transient HomeBusy error and never authentication or integrity errors.
    deadline = time.monotonic() + 90
    while True:
        try:
            home.ActivateHome(name, secret(value), timeout=180)
            return
        except dbus.DBusException as exc:
            if exc.get_dbus_name() != "org.freedesktop.home1.HomeBusy" or time.monotonic() >= deadline:
                raise
            print("QA_HOME_BUSY_RETRY", name, flush=True)
            time.sleep(1)

try:
    probe_run("lifecycle", [], b"\n".join(values) + b"\n")
    subprocess.run(["/usr/lib/tuxos/verify-home", "/home/kcmtest.home"], check=True)
    assert "sudo" not in subprocess.check_output(["id", "-Gn", "kcmtest"], text=True).split()
    bus = dbus.SystemBus()
    home = dbus.Interface(bus.get_object("org.freedesktop.home1", "/org/freedesktop/home1"),
                         "org.freedesktop.home1.Manager")
    try:
        home.AuthenticateHome("kcmtest", secret(values[1]), timeout=60)
    except dbus.DBusException as exc:
        assert exc.get_dbus_name() == "org.freedesktop.home1.BadPassword"
    else:
        raise RuntimeError("Old credential still accepted")
    pam_login(values[2])
    wait_home_inactive("kcmtest")
    activate_after_logout("kcmtest", values[2])
    assert os.path.ismount("/home/kcmtest")
    assert Path("/home/kcmtest/.qa-kcm-login").is_file()
    print("QA_KCM_PAM_LOGIN", flush=True)
    home.DeactivateHome("kcmtest", timeout=60)
    wait_home_inactive("kcmtest")
    print("QA_KCM_LUKS_PASSWORD", flush=True)
    accounts = dbus.Interface(bus.get_object("org.freedesktop.Accounts", "/org/freedesktop/Accounts"),
                             "org.freedesktop.Accounts")
    user = bus.get_object("org.freedesktop.Accounts", accounts.FindUserByName("astronaut"))
    icon = Path(str(dbus.Interface(user, "org.freedesktop.DBus.Properties").Get("org.freedesktop.Accounts.User", "IconFile")))
    avatar = Path("/var/cache/systemd/home/astronaut/avatar")
    assert icon.is_file() and avatar.is_file()
    # Both images must match even if AccountsService re-encoded the PNG.
    from PyQt6.QtGui import QImage
    a, b = QImage(str(icon)), QImage(str(avatar))
    assert not a.isNull() and not b.isNull()
    assert a.convertToFormat(QImage.Format.Format_ARGB32) == b.convertToFormat(QImage.Format.Format_ARGB32)
    with Path("/var/lib/tuxos/qa-kcm-avatar.sha256").open("wb") as hashes:
        subprocess.run(["sha256sum", str(avatar), str(icon)], stdout=hashes, check=True)
    print("QA_KCM_AVATAR_SYNC", flush=True)
    # A standard user without admin authorization must not get the privileged
    # action. No test-specific authorization rules or root KCM are installed.
    denied = subprocess.run(["runuser", "-u", "kcmtest", "--", "sh", "-c",
                             'pkcheck --action-id org.freedesktop.home1.create-home --process "$$"'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    assert denied.returncode in (1, 2)
    print("QA_KCM_POLKIT_DENIED", flush=True)
    if (inbox / "avatar-visual-mode").is_file():
        # Actual installed package from the signed candidate, not a bind
        # override. Both LUKS homes must be unmounted and homed inactive.
        assert subprocess.check_output(["dpkg-query","-W","-f=${Version}","plasma-login-manager"],text=True) == "6.7.4-3+tuxos1"
        assert a.pixelColor(a.width()//2,a.height()//2).getRgb()[:3] == (36,230,91)
        sid=subprocess.check_output(["loginctl","show-seat","seat0","-p","ActiveSession","--value"],text=True).strip()
        assert subprocess.check_output(["loginctl","show-session",sid,"-p","Name","--value"],text=True).strip()=="astronaut"
        subprocess.run(["loginctl","terminate-session",sid],check=True)
        def locked():
            states={str(row[0]):str(row[2]) for row in home.ListHomes(timeout=5)}
            return all(states.get(n)=="inactive" and not os.path.ismount("/home/"+n)
                       for n in ("astronaut","kcmtest"))
        binary,=[Path(x) for x in subprocess.check_output(
            ["dpkg-query","-L","plasma-login-manager"],text=True).splitlines()
            if x.endswith("/plasma-login-greeter")]
        assert binary.is_file() and os.statvfs(binary).f_flag & os.ST_RDONLY
        assert subprocess.check_output(["findmnt","-rn","-T",str(binary),"-o","TARGET"],text=True).strip()=="/usr"
        import pwd
        greeter_uid=pwd.getpwnam("plasmalogin").pw_uid
        st=binary.stat()
        ready=False
        for n in range(90):
            if locked():
                for process in Path("/proc").iterdir():
                    if not process.name.isdigit():
                        continue
                    try:
                        exe=(process/"exe").stat()
                        if process.stat().st_uid==greeter_uid and (exe.st_dev,exe.st_ino)==(st.st_dev,st.st_ino):
                            ready=True
                            break
                    except (OSError,ValueError):
                        pass
                if ready: break
            time.sleep(1)
        assert ready and locked(), "Installed greeter did not run with both encrypted homes locked"
        print("QA_AVATAR_INSTALLED_PACKAGE_EXEC",flush=True)
        print("QA_AVATAR_VISUAL_READY",flush=True)
        while True:
            assert locked()
            time.sleep(1)
    probe_run("remove", ["--remove"], b"")
    assert subprocess.run(["getent", "passwd", "kcmtest"], stdout=subprocess.DEVNULL).returncode != 0
    assert not Path("/home/kcmtest.home").exists()
    print("QA_KCM_RUNTIME", flush=True)
finally:
    shutil.rmtree(probe_dir)

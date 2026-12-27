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


def session_command(name, *args, check=True):
    user_id = subprocess.check_output(["id", "-u", name], text=True).strip()
    return subprocess.run(["runuser", "-u", name, "--", "env",
                           f"XDG_RUNTIME_DIR=/run/user/{user_id}",
                           f"DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/{user_id}/bus",
                           *args], check=check, timeout=30,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

def session_property(session, prop):
    return subprocess.check_output(["loginctl", "show-session", session,
                                    "-p", prop, "--value"], text=True).strip()

def active_session():
    return subprocess.check_output(["loginctl", "show-seat", "seat0",
                                    "-p", "ActiveSession", "--value"], text=True).strip()

def wait_until(predicate, description, timeout=90):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            value = predicate()
            if value:
                return value
        except (FileNotFoundError, ProcessLookupError, subprocess.CalledProcessError):
            pass
        time.sleep(1)
    raise RuntimeError("Fast-switch test timed out: " + description)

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

def process_ids(name, process):
    result = subprocess.run(["pgrep", "-u", name, "-x", process], text=True,
                            capture_output=True)
    return result.stdout.split() if result.returncode == 0 else []

def graphical(name):
    session = active_session()
    if not session or session_property(session, "Name") != name:
        return None
    if session_property(session, "Type") != "wayland" or session_property(session, "Class") != "user":
        return None
    shell = process_ids(name, "plasmashell")
    if not shell or not process_ids(name, "ksmserver"):
        return None
    if not os.path.ismount("/home/" + name):
        return None
    if session_property(session, "LockedHint") == "yes":
        return None
    return session, shell

def inspect_desktop(name):
    """Read only HOME/XDG paths, never dump a process's credential environment."""
    expected = "/home/" + name
    assert os.path.ismount(expected)
    for app in ("plasmashell", "ksmserver", "kwin_wayland"):
        ids = process_ids(name, app)
        assert ids, "Missing desktop process " + name + " " + app
        for pid in ids:
            env = dict(x.split(b"=", 1) for x in Path(f"/proc/{pid}/environ").read_bytes().split(b"\0") if b"=" in x)
            home_dir = os.fsdecode(env.get(b"HOME", b""))
            xdg = os.fsdecode(env.get(b"XDG_CONFIG_HOME", b""))
            # An empty XDG_CONFIG_HOME means the standard HOME/.config default.
            print("QA_SWITCH_ENV", name, app, "HOME=" + home_dir,
                  "XDG_CONFIG_HOME=" + xdg, flush=True)
            assert home_dir == expected, "Wrong HOME for " + app
            assert not xdg or xdg == expected + "/.config", "Wrong XDG_CONFIG_HOME for " + app
    manager = session_command(name, "systemctl", "--user", "show-environment")
    env = dict(line.split("=", 1) for line in manager.stdout.splitlines() if "=" in line)
    print("QA_SWITCH_MANAGER", name, "HOME=" + env.get("HOME", ""),
          "XDG_CONFIG_HOME=" + env.get("XDG_CONFIG_HOME", ""), flush=True)
    assert env.get("HOME") == expected
    assert not env.get("XDG_CONFIG_HOME") or env["XDG_CONFIG_HOME"] == expected + "/.config"
    # Do not overwrite the user's actual KConfig files. Test an ephemeral
    # file in the user's real configuration directory via their user manager.
    session_command(name, "systemd-run", "--user", "--wait", "--pipe", "--collect",
                    "/bin/sh", "-ec",
                    'test "$HOME" = "$1"; d="${XDG_CONFIG_HOME:-$HOME/.config}"; test -d "$d"; f=$(mktemp "$d/.qa-switch-XXXXXX"); rm "$f"',
                    "qa", expected)
    session_command(name, "/bin/sh", "-ec",
                    'umask 077; echo "$1" > "$HOME/.qa-switch-private"', "qa", name)

def check_other_home(name, other):
    result = session_command(name, "test", "-r", f"/home/{other}/.qa-switch-private", check=False)
    assert result.returncode == 1, "Other account's private marker is readable"

def avatar_visibility(name, icon):
    # The greeter uses KUser::faceIconPath (AccountsService icon directory,
    # then ~/.face.icon). Compare that actual path and the portable homed
    # blob, not merely root's ability to open the files.
    paths = [Path(f"/var/cache/systemd/home/{name}/avatar"),
             Path(f"/var/lib/AccountsService/icons/{name}"), icon]
    for path in dict.fromkeys(paths):
        for reader in ("astronaut", "kcmtest", "plasmalogin"):
            result = session_command(reader, "test", "-r", str(path), check=False)
            print("QA_SWITCH_AVATAR", name, reader, path, result.returncode == 0, flush=True)

def greeter_sessions():
    # Do not act on a stale graphical seat. The upstream greeter remains
    # alive for a five-second handoff after a fresh login, then closes.
    sessions = subprocess.check_output(["loginctl", "list-sessions", "--no-legend", "--no-pager"],
                                       text=True).splitlines()
    ids = [line.split()[0] for line in sessions if line.strip()]
    result = []
    for session in ids:
        try:
            if session_property(session, "Class") == "greeter":
                result.append(session)
        except subprocess.CalledProcessError:
            pass
    return result

def report_seat(label):
    # Only bounded logind identity/state/VT metadata and KWin presence. Do
    # not dump PAM, process environments, account records or credentials.
    active = active_session()
    vt = Path("/sys/class/tty/tty0/active").read_text().strip()
    greeters = greeter_sessions()
    details = []
    for session in greeters:
        try:
            details.append(session + ":" + session_property(session, "State") + ":tty" +
                           session_property(session, "VTNr"))
        except subprocess.CalledProcessError:
            details.append(session + ":closed")
    print("QA_SWITCH_SEAT", label, "active=" + active, "vt=" + vt,
          "greeters=" + ",".join(details),
          "kwin=" + ",".join(process_ids("plasmalogin", "kwin_wayland")), flush=True)

def wait_fresh_login_handoff(name):
    report_seat("after-fresh-" + name)
    wait_until(lambda: not greeter_sessions() and
               not process_ids("plasmalogin", "kwin_wayland"),
               "previous greeter completed its upstream login handoff", 30)
    report_seat("handoff-complete-" + name)

def switch_screen(name, session):
    # The same DisplayManager seat API used by Plasma's Switch User action.
    # Lock the original session first; the new session must not replace it.
    session_command(name, "busctl", "--user", "call", "org.freedesktop.ScreenSaver",
                    "/ScreenSaver", "org.freedesktop.ScreenSaver", "Lock")
    wait_until(lambda: session_property(session, "LockedHint") == "yes",
               name + " screen locked")
    report_seat("locked-" + name)
    session_command(name, "busctl", "call", "org.freedesktop.DisplayManager",
                    "/org/freedesktop/DisplayManager/Seat0",
                    "org.freedesktop.DisplayManager.Seat", "SwitchToGreeter")
    wait_until(lambda: active_session() and session_property(active_session(), "Class") == "greeter",
               "greeter activated")
    report_seat("switched-from-" + name)

def login_marker(label, name):
    # Wait for the actual greeter seat, then the host selects the rendered
    # account and enters its disposable credential via the virtual keyboard.
    wait_until(lambda: active_session() and session_property(active_session(), "Class") == "greeter",
               "greeter before " + name)
    report_seat("before-" + label)
    print("QA_SWITCH_LOGIN_" + label, flush=True)
    deadline = time.monotonic() + 150
    report_after = time.monotonic() + 5
    while time.monotonic() < deadline:
        try:
            ready = graphical(name)
        except (FileNotFoundError, ProcessLookupError, subprocess.CalledProcessError):
            ready = None
        if ready:
            report_seat("login-complete-" + label)
            return ready
        if time.monotonic() >= report_after:
            try:
                report_seat("waiting-" + label)
            except (FileNotFoundError, ProcessLookupError, subprocess.CalledProcessError):
                pass
            report_after = time.monotonic() + 5
        time.sleep(1)
    raise RuntimeError("Fast-switch test timed out: " + name + " graphical login")

def fixed_home_sizes():
    sizes={}
    for name in ("astronaut","kcmtest"):
        st=Path("/home/"+name+".home").stat()
        assert st.st_size >= 1024**3
        assert st.st_blocks*512 >= st.st_size, "Fixed encrypted home lost its allocation"
        if os.path.ismount("/home/"+name):
            fs=subprocess.check_output(["findmnt","-rnM","/home/"+name,"-o","FSTYPE"],text=True).strip()
            assert fs=="ext4", "Inconsistent encrypted home filesystem"
        sizes[name]=st.st_size
    return sizes


def fast_switch(icon):
    initial, _ = wait_until(lambda: graphical("astronaut"), "initial admin session")
    inspect_desktop("astronaut")
    sizes=fixed_home_sizes()
    avatar_visibility("astronaut", icon)
    # Set up Jens's ordering: normal user starts first, then a NEW admin
    # session while the normal session remains online. End the initial QA
    # setup session with logind, waiting for homed to lock the home.
    subprocess.run(["loginctl", "terminate-session", initial], check=True)
    wait_until(lambda: not process_ids("astronaut", "plasmashell"), "admin setup logout")
    wait_home_inactive("astronaut")
    assert fixed_home_sizes()==sizes
    normal, normal_shell = login_marker("NORMAL", "kcmtest")
    inspect_desktop("kcmtest")
    assert fixed_home_sizes()==sizes
    wait_fresh_login_handoff("kcmtest")
    switch_screen("kcmtest", normal)
    admin, admin_shell = login_marker("ADMIN", "astronaut")
    inspect_desktop("astronaut")
    assert fixed_home_sizes()==sizes
    assert admin != initial
    assert process_ids("kcmtest", "plasmashell") == normal_shell
    assert session_property(normal, "LockedHint") == "yes"
    check_other_home("astronaut", "kcmtest")
    check_other_home("kcmtest", "astronaut")
    print("QA_SWITCH_NORMAL_TO_ADMIN", flush=True)
    wait_fresh_login_handoff("astronaut")
    switch_screen("astronaut", admin)
    returned, shell = login_marker("NORMAL_RETURN", "kcmtest")
    assert returned == normal and shell == normal_shell
    inspect_desktop("kcmtest")
    assert process_ids("astronaut", "plasmashell") == admin_shell
    assert session_property(admin, "LockedHint") == "yes"
    print("QA_SWITCH_ADMIN_TO_NORMAL", flush=True)
    switch_screen("kcmtest", normal)
    returned, shell = login_marker("ADMIN_RETURN", "astronaut")
    assert returned == admin and shell == admin_shell
    inspect_desktop("astronaut")
    assert process_ids("kcmtest", "plasmashell") == normal_shell
    subprocess.run(["loginctl", "terminate-session", normal], check=True)
    wait_until(lambda: not process_ids("kcmtest", "plasmashell"), "normal logout")
    wait_home_inactive("kcmtest")
    assert graphical("astronaut") == (admin, admin_shell)
    # Reverse fresh-login order: admin is first and remains online while
    # an entirely new normal session is established, then reused.
    assert fixed_home_sizes()==sizes
    switch_screen("astronaut",admin)
    next_normal,next_shell=login_marker("NORMAL_FRESH","kcmtest")
    assert next_normal != normal
    inspect_desktop("kcmtest")
    assert process_ids("astronaut","plasmashell")==admin_shell
    assert session_property(admin,"LockedHint")=="yes"
    assert fixed_home_sizes()==sizes
    check_other_home("kcmtest","astronaut")
    wait_fresh_login_handoff("kcmtest")
    switch_screen("kcmtest",next_normal)
    returned,shell=login_marker("ADMIN_REUSE","astronaut")
    assert returned==admin and shell==admin_shell
    inspect_desktop("astronaut")
    assert process_ids("kcmtest","plasmashell")==next_shell
    subprocess.run(["loginctl","terminate-session",next_normal],check=True)
    wait_until(lambda: not process_ids("kcmtest","plasmashell"),"second normal logout")
    wait_home_inactive("kcmtest")
    assert fixed_home_sizes()==sizes
    assert graphical("astronaut")== (admin,admin_shell)
    print("QA_SWITCH_BOTH_FRESH_LOGIN_ORDERS",flush=True)
    print("QA_SWITCH_FIXED_HOME_CAPACITY_PRESERVED",flush=True)
    print("QA_SWITCH_SESSION_ISOLATION", flush=True)

def guard_native():
    # This mode exists only on the test-update disk of the isolated VM.
    # Replace the disposable secondary test account with a legacy-format
    # sparse LUKS/ext4 account. Never change an installed user's record.
    assert (inbox / "guard-native-mode").is_file()
    probe_run("remove", ["--remove"], b"")
    assert not Path("/home/kcmtest.home").exists()
    name="legacyqa"
    assert not Path("/home/"+name+".home").exists()
    password=values[2]
    hashed=subprocess.check_output(["mkpasswd","--method=yescrypt","--stdin"],
                                   input=password+b"\n").decode().strip()
    assert hashed.startswith("$y$")
    record=dict(userName=name,realName="Cosmonaut",storage="luks",fileSystemType="ext4",
                diskSize=2*1024**3,autoResizeMode="off",rebalanceWeight=0,
                luksDiscard=False,luksOfflineDiscard=True,disposition="regular",
                privileged={"hashedPassword":[hashed]},
                secret={"password":[password.decode("ascii")]})
    home.CreateHome(json.dumps(record),timeout=600)
    del record,hashed
    if os.path.ismount("/home/"+name):
        home.DeactivateHome(name,timeout=180)
    wait_home_inactive(name)
    assert subprocess.check_output(["dpkg-query","-W","-f=${Version}","plasma-login-manager"],text=True)=="6.7.4-3+tuxos2"
    helper,=[Path(x) for x in subprocess.check_output(
        ["dpkg-query","-L","plasma-login-manager"],text=True).splitlines()
        if x.endswith("/plasmalogin-helper")]
    assert helper.is_file() and os.statvfs(helper).f_flag & os.ST_RDONLY
    assert subprocess.check_output(["findmnt","-rn","-T",str(helper),"-o","TARGET"],text=True).strip()=="/usr"
    assert b"Refusing graphical login: encrypted home unavailable" in helper.read_bytes()
    print("QA_GRAPHICAL_GUARD_INSTALLED_ELF",flush=True)
    import re
    def journal_count(pattern, installed_helper=False):
        command=["journalctl","-b","-u","plasmalogin.service","--no-pager","-o","cat"]
        if installed_helper: command.append("_EXE="+str(helper))
        return len(re.findall(pattern,subprocess.check_output(command,text=True),re.I))
    initial,admin_shell=wait_until(lambda:graphical("astronaut"),"admin session")
    inspect_desktop("astronaut")
    wait_fresh_login_handoff("astronaut")
    switch_screen("astronaut",initial)
    wrong_pattern=r'Authentication for user\s+["\x27]?legacyqa["\x27]?\s+failed|pam_systemd_home\(plasmalogin:auth\): Failed to acquire home for user legacyqa'
    before=journal_count(wrong_pattern)
    print("QA_SWITCH_LOGIN_NORMAL_BAD",flush=True)
    wait_until(lambda:journal_count(wrong_pattern)>before,"wrong password rejected",60)
    wait_until(lambda:active_session() and session_property(active_session(),"Class")=="greeter","greeter remains after wrong password")
    assert not os.path.ismount("/home/"+name) and not process_ids(name,"plasmashell")
    assert process_ids("astronaut","plasmashell")==admin_shell
    print("QA_GRAPHICAL_WRONG_PASSWORD_DENIED",flush=True)
    legacy,_=login_marker("NORMAL",name)
    inspect_desktop(name)
    wait_fresh_login_handoff(name)
    switch_screen(name,legacy)
    returned,shell=login_marker("ADMIN_RETURN","astronaut")
    assert returned==initial and shell==admin_shell
    subprocess.run(["loginctl","terminate-session",legacy],check=True)
    wait_until(lambda:not process_ids(name,"plasmashell"),"legacy logout")
    wait_home_inactive(name)
    primary=Path("/home/"+name+".home").stat()
    outstanding=primary.st_size-primary.st_blocks*512
    assert outstanding>256*1024**2,"Legacy fixture must have a genuinely sparse encrypted image"
    free=os.statvfs("/home")
    available=free.f_bavail*free.f_frsize
    assert available>outstanding
    # Simulate the old commitment race without modifying the home itself:
    # reserve backing-filesystem space with one test-only file.
    filler=Path("/home/.tuxos-ci-legacy-pressure")
    assert not filler.exists()
    try:
        fd=os.open(filler,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        try: os.posix_fallocate(fd,0,available-128*1024**2)
        finally: os.close(fd)
        free=os.statvfs("/home")
        assert outstanding>free.f_bavail*free.f_frsize
        print("QA_GRAPHICAL_LEGACY_SPARSE_COMMITMENT",flush=True)
        switch_screen("astronaut",initial)
        guard_pattern=r'Refusing graphical login: encrypted home unavailable'
        before=journal_count(guard_pattern,True)
        no_space_pattern=r'Not enough disk space for home legacyqa'
        space_before=journal_count(no_space_pattern)
        print("QA_SWITCH_LOGIN_LEGACY_ENOSPC",flush=True)
        wait_until(lambda:journal_count(guard_pattern,True)>before,"native installed guard",150)
        assert journal_count(no_space_pattern)>space_before,"auth did not encounter actual ENOSPC"
        wait_until(lambda:active_session() and session_property(active_session(),"Class")=="greeter","greeter stays after ENOSPC")
        assert not os.path.ismount("/home/"+name) and not process_ids(name,"plasmashell")
        assert process_ids("astronaut","plasmashell")==admin_shell
        assert session_property(initial,"LockedHint")=="yes"
        print("QA_GRAPHICAL_ENOSPC_DENIED",flush=True)
        print("QA_GRAPHICAL_GUARD_COMPLETE",flush=True)
        while True:
            assert not os.path.ismount("/home/"+name) and not process_ids(name,"plasmashell")
            assert process_ids("astronaut","plasmashell")==admin_shell
            time.sleep(1)
    finally:
        filler.unlink(missing_ok=True)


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
        assert subprocess.check_output(["dpkg-query","-W","-f=${Version}","plasma-login-manager"],text=True) == "6.7.4-3+tuxos2"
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
    if (inbox / "guard-native-mode").is_file():
        guard_native()
    fast_switch(icon)
    probe_run("remove", ["--remove"], b"")
    assert subprocess.run(["getent", "passwd", "kcmtest"], stdout=subprocess.DEVNULL).returncode != 0
    assert not Path("/home/kcmtest.home").exists()
    print("QA_KCM_RUNTIME", flush=True)
finally:
    shutil.rmtree(probe_dir)

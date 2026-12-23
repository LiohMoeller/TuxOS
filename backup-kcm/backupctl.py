#!/usr/bin/python3
"""User-only Restic orchestration. No shell, no root, no in-place restores."""
import datetime as dt
import fcntl
import gettext
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile
from urllib.parse import quote, urlsplit, urlunsplit

RESTIC = "/usr/bin/restic"
RCLONE = "/usr/bin/rclone"
SYSTEMCTL = "/usr/bin/systemctl"
HOME = Path.home()
ROOT = HOME / ".config/tuxos-backup"
RECOVERY = HOME / "TuxOS-Recovered"
TIMERS = {"daily": "tuxos-backup-daily.timer", "weekly": "tuxos-backup-weekly.timer"}
ID = re.compile(r"[0-9a-f]{64}\Z")


class Error(Exception):
    pass


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def directory():
    ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
    if ROOT.is_symlink() or ROOT.resolve() != ROOT or ROOT.stat().st_uid != os.getuid():
        raise Error("storage")
    ROOT.chmod(0o700)


def read(name, default=None):
    try:
        path = ROOT / name
        if path.is_symlink() or path.stat().st_uid != os.getuid() or path.stat().st_mode & 0o077:
            raise Error("storage")
        return json.loads(path.read_text())
    except FileNotFoundError:
        return default


def write(name, data):
    directory()
    with tempfile.NamedTemporaryFile(dir=ROOT, mode="w", encoding="utf-8", delete=False) as f:
        path = Path(f.name)
        try:
            os.fchmod(f.fileno(), 0o600)
            json.dump(data, f)
            f.flush()
            os.fsync(f.fileno())
            path.replace(ROOT / name)
        finally:
            path.unlink(missing_ok=True)


def lock():
    directory()
    fd = os.open(ROOT / "operation.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        raise Error("busy") from None
    return os.fdopen(fd, "r+")


def clean_env():
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("RESTIC_", "RCLONE_"))}
    env["LC_ALL"] = "C"
    return env


def execute(args, *, env=None, data=None, timeout=None):
    # Never print command output, arguments or secrets to journal/UI. All
    # passwords travel through a private stdin pipe or child process environment.
    try:
        result = subprocess.run(args, input=data, text=True, capture_output=True,
                                env=env or clean_env(), timeout=timeout, check=False)
    except (OSError, subprocess.SubprocessError):
        raise Error("operation") from None
    if result.returncode:
        if "wrong password" in result.stderr.lower() or "no key found" in result.stderr.lower():
            raise Error("password")
        if result.returncode == 3 and "backup" in args:
            raise Error("incomplete")
        raise Error("operation")
    return result.stdout


def field(value, minimum=1, maximum=4096):
    if (not isinstance(value, str) or not minimum <= len(value) <= maximum
            or any(ord(c) < 32 or ord(c) == 127 for c in value)):
        raise Error("invalid")
    return value


def dav_url(server, user):
    server = field(server, maximum=1024).strip().rstrip("/")
    parts = urlsplit(server)
    if (parts.scheme != "https" or not parts.hostname or parts.username is not None
            or parts.password is not None or parts.fragment or parts.query
            or "/remote.php/" in parts.path):
        raise Error("nextcloud_url")
    # The server may be installed in a subdirectory.
    path = parts.path.rstrip("/") + "/remote.php/dav/files/" + quote(user, safe="") + "/"
    return urlunsplit(("https", parts.netloc, path, "", ""))


def configure_data(data):
    password = field(data.get("password"), minimum=8)
    if data.get("kind") == "local":
        path = Path(field(data.get("local"))).expanduser()
        if not path.is_absolute() or not path.is_dir():
            raise Error("storage")
        path = path.resolve()
        if path == Path("/") or path.is_relative_to(HOME) or HOME.is_relative_to(path):
            raise Error("storage")
        return {"kind": "local", "local": str(path), "password": password}
    if data.get("kind") != "nextcloud":
        raise Error("invalid")
    user = field(data.get("username"), maximum=256)
    token = field(data.get("token"))
    server = field(data.get("server"), maximum=1024).strip().rstrip("/")
    url = dav_url(server, user)
    folder = field(data.get("folder"), maximum=80)
    if folder in (".", "..") or not re.fullmatch(r"[\w .-]+", folder):
        raise Error("invalid")
    obscured = execute([RCLONE, "obscure", "-"], data=token, timeout=20).strip()
    if not obscured:
        raise Error("operation")
    return {"kind": "nextcloud", "server": server, "url": url, "username": user,
            "folder": folder, "token": obscured, "password": password}


def repo_environment(config):
    env = clean_env()
    env["RESTIC_PASSWORD"] = config["password"]
    if config["kind"] == "local":
        path = Path(config["local"])
        if not path.is_dir() or path.resolve() != path:
            raise Error("storage")
        return str(path), env
    if config["kind"] != "nextcloud":
        raise Error("storage")
    # Restic packs need only standard HTTPS WebDAV operations. Nextcloud's
    # vendor-specific modification-time PATCH and chunk protocol are unnecessary
    # here and may be rejected by compatible WebDAV reverse proxies.
    env.update(RCLONE_CONFIG="/dev/null", RCLONE_CONFIG_TUXOS_TYPE="webdav",
               RCLONE_CONFIG_TUXOS_VENDOR="other",
               RCLONE_CONFIG_TUXOS_URL=config["url"], RCLONE_CONFIG_TUXOS_USER=config["username"],
               RCLONE_CONFIG_TUXOS_PASS=config["token"])
    return "rclone:tuxos:" + config["folder"], env


def restic(config, *args, timeout=None):
    repo, env = repo_environment(config)
    return execute([RESTIC, "--repo", repo, *args], env=env, timeout=timeout)


def public_status():
    config = read("config.json")
    status = read("status.json", {})
    result = {"configured": bool(config), "schedule": "off", "running": False,
              "lastBackup": status.get("lastBackup", ""), "lastError": status.get("lastError", "")}
    if config:
        result.update({k: config[k] for k in ("kind", "server", "username", "folder", "local") if k in config})
        for schedule, unit in TIMERS.items():
            r = subprocess.run([SYSTEMCTL, "--user", "is-enabled", unit],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
            if r.returncode == 0:
                result["schedule"] = schedule
        r = subprocess.run([SYSTEMCTL, "--user", "show", "-p", "ActiveState", "--value", "tuxos-backup.service"],
                           text=True, capture_output=True, timeout=10)
        result["running"] = r.returncode == 0 and r.stdout.strip() in ("active", "activating", "reloading")
    return result


def configure(data):
    config = configure_data(data)
    mode = data.get("mode")
    if mode == "new":
        restic(config, "init", timeout=180)
    elif mode != "existing":
        raise Error("invalid")
    # Existing mode authenticates and opens the current repository only.
    restic(config, "snapshots", "--json", timeout=180)
    # Preserve configuration on failed attempts; never remove remote data.
    if read("config.json"):
        set_schedule("off")
    write("config.json", config)
    write("status.json", {})
    return public_status()


def require_config():
    config = read("config.json")
    if not config:
        raise Error("not_configured")
    return config


def set_schedule(schedule):
    if schedule not in {"off", *TIMERS}:
        raise Error("invalid")
    if schedule != "off":
        require_config()
    for name, unit in TIMERS.items():
        if name != schedule:
            execute([SYSTEMCTL, "--user", "disable", "--now", unit], timeout=30)
    if schedule in TIMERS:
        execute([SYSTEMCTL, "--user", "enable", "--now", TIMERS[schedule]], timeout=30)
    return public_status()


def pattern(path):
    # Restic uses shell-like path patterns; escape paths literally, including
    # filenames with square brackets, stars, question marks and backslashes.
    return re.sub(r"([\\*?\[\]])", r"\\\1", str(path))


def save_backup():
    config = require_config()
    previous = read("status.json", {})
    exclude = (ROOT, RECOVERY, HOME / ".identity", HOME / ".identity-blob",
               HOME / ".cache", HOME / ".local/share/Trash")
    flags = [f"--exclude={pattern(p)}" for p in exclude]
    try:
        restic(config, "backup", "--quiet", "--one-file-system", "--exclude-caches",
               "--tag", "tuxos-home", *flags, str(HOME))
    except Error as exc:
        write("status.json", dict(previous, lastError=str(exc), lastAttempt=now()))
        raise
    write("status.json", {"lastBackup": now(), "lastAttempt": now(), "lastError": ""})


def snapshots():
    config = require_config()
    items = json.loads(restic(config, "snapshots", "--json", timeout=180) or "[]") or []
    return {"snapshots": sorted([{"id": item["id"], "time": item["time"],
                                  "host": item.get("hostname", ""), "paths": item.get("paths", [])}
                                 for item in items if ID.fullmatch(item.get("id", ""))],
                                key=lambda item: item["time"], reverse=True)}


def snapshot_id(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise Error("invalid")
    return value


def snapshot_path(value):
    if not isinstance(value, str) or not value.startswith("/") or "\x00" in value:
        raise Error("invalid")
    path = PurePosixPath(value)
    if ".." in path.parts or str(path) != value:
        raise Error("invalid")
    return value


def listing(data):
    selected = snapshot_id(data.get("id"))
    folder = snapshot_path(data.get("path"))
    config = require_config()
    files = []
    for line in restic(config, "ls", "--json", selected, folder, timeout=180).splitlines():
        item = json.loads(line)
        path = item.get("path")
        if not path or path == folder or str(PurePosixPath(path).parent) != folder:
            continue
        # Display only actual snapshot entries, not the metadata header.
        kind = item.get("type", "")
        if kind not in ("file", "dir", "symlink"):
            continue
        files.append(dict(path=path, name=PurePosixPath(path).name, directory=kind=="dir"))
    return {"entries": sorted(files, key=lambda e: (not e["directory"], e["name"].casefold())),
            "path": folder, "parent": str(PurePosixPath(folder).parent)}


def restore(data):
    selected = snapshot_id(data.get("id"))
    path = snapshot_path(data.get("path", "/"))
    config = require_config()
    RECOVERY.mkdir(mode=0o700, exist_ok=True)
    if RECOVERY.is_symlink() or RECOVERY.resolve() != RECOVERY or RECOVERY.stat().st_uid != os.getuid():
        raise Error("storage")
    # Every restoration gets a fresh destination. Never use --delete,
    # never overwrite the active home, never follow an existing recovery symlink.
    target = Path(tempfile.mkdtemp(prefix=dt.datetime.now().strftime("%Y%m%d-"), dir=RECOVERY))
    args = ["restore", selected, "--target", str(target), "--overwrite", "never", "--verify"]
    if path != "/":
        args += ["--include=" + pattern(path)]
    restic(config, *args)
    return {"target": str(target)}


def request(data):
    action = data.get("action")
    if action == "status":
        return public_status()
    if action == "start":
        require_config()
        execute([SYSTEMCTL, "--user", "start", "--no-block", "tuxos-backup.service"], timeout=30)
        return dict(public_status(), running=True)
    with lock():
        if action == "configure":
            return configure(data)
        if action == "schedule":
            return set_schedule(data.get("schedule"))
        if action == "snapshots":
            return snapshots()
        if action == "list":
            return listing(data)
        if action == "restore":
            return restore(data)
        if action == "backup":
            save_backup()
            return public_status()
    raise Error("invalid")


def main():
    os.umask(0o077)
    if os.getuid() == 0:
        return 1
    try:
        data = {"action": "backup"} if sys.argv[1:] == ["--automatic"] else json.loads(sys.stdin.buffer.readline(65536))
        result = request(data)
        print(json.dumps(dict(ok=True, **result), ensure_ascii=False))
        return 0
    except Error as exc:
        if sys.argv[1:] == ["--automatic"]:
            try:
                tr = gettext.translation("kcm_tuxos_backup", fallback=True).gettext
                subprocess.run(["/usr/bin/notify-send", "TuxOS", tr("Automatic backup failed. Open Backup in System Settings for details.")],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
            except (OSError, subprocess.SubprocessError):
                pass
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 1
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        print('{"ok": false, "error": "operation"}')
        return 1


if __name__ == "__main__":
    sys.exit(main())

"""Copy one explicitly approved, persisted system-wide Wi-Fi keyfile.

Only NetworkManager's root-owned on-disk keyfile is read. Never request
secrets from an agent, print a profile, or pass it to a child process.
"""
import configparser
import contextlib
from dataclasses import dataclass, field
import os
from pathlib import Path
import re
import stat
import uuid

DIRECTORY = Path("etc/NetworkManager/system-connections")
MAX_PROFILE = 64 * 1024
NM = "org.freedesktop.NetworkManager"

# Support normal Personal/open infrastructure profiles. Unknown settings,
# enterprise authentication, references to other profiles and external files
# are deliberately not migrated. Preserve the complete accepted keyfile.
KEYS = {
    "connection": set("id uuid type interface-name timestamp autoconnect autoconnect-priority autoconnect-retries permissions metered multi-connect".split()),
    "wifi": set("ssid mode bssid mac-address cloned-mac-address mac-address-blacklist mac-address-denylist band channel hidden powersave mtu mac-address-randomization security wake-on-wlan".split()),
    "wifi-security": set("key-mgmt auth-alg psk psk-flags pmf proto pairwise group group-mgmt wps-method fils".split()),
    "ipv4": set("method may-fail route-metric never-default ignore-auto-dns ignore-auto-routes".split()),
    "ipv6": set("method addr-gen-mode ip6-privacy may-fail route-metric never-default ignore-auto-dns ignore-auto-routes".split()),
    "proxy": set(),
}


@dataclass(frozen=True, repr=False)
class Profile:
    uuid: str
    data: bytes = field(repr=False)


def canonical_uuid(value):
    value = str(value)
    if str(uuid.UUID(value)) != value:
        raise ValueError("unsupported Wi-Fi profile")
    return value


def check_keyfile(data, expected_uuid, expected_ssid, key_mgmt):
    """The keyfile and active settings must agree on identity and security."""
    if not data or len(data) > MAX_PROFILE or b"\0" in data:
        raise ValueError("unsupported Wi-Fi profile")
    from gi.repository import GLib
    decoded = data.decode("utf-8", "strict")
    # GLib (also used by NM) is authoritative for escape handling. The
    # second strict parse rejects ambiguous repeated sections/keys.
    strict = configparser.ConfigParser(interpolation=None, strict=True,
        delimiters=("=",), comment_prefixes=("#",), empty_lines_in_values=False)
    strict.optionxform = str
    strict.read_string(decoded)
    if strict.defaults() or any("\n" in value for section in strict.sections()
                               for value in strict[section].values()):
        raise ValueError("unsupported Wi-Fi profile")
    keyfile = GLib.KeyFile()
    keyfile.load_from_data(decoded, len(data), GLib.KeyFileFlags.NONE)
    groups = set(keyfile.get_groups()[0])
    if groups != set(strict.sections()) or not {"connection", "wifi", "ipv4", "ipv6"} <= groups:
        raise ValueError("unsupported Wi-Fi profile")
    for group in groups:
        keys = set(keyfile.get_keys(group)[0])
        if keys != set(strict[group]) or not keys <= KEYS.get(group, set()) or group not in KEYS:
            raise ValueError("unsupported Wi-Fi profile")

    def value(group, key, default=""):
        if group not in groups or key not in strict[group]:
            return default
        return keyfile.get_string(group, key)

    # Obsolete decimal-byte SSID syntax and escaped/special byte SSIDs
    # are not interpreted independently of NetworkManager. Skip them.
    raw_ssid = keyfile.get_value("wifi", "ssid")
    if ("\\" in raw_ssid or re.fullmatch(r"(?:[0-9]+;)+", raw_ssid)
            or value("wifi", "ssid").encode() != expected_ssid):
        raise ValueError("unsupported Wi-Fi profile")
    if (canonical_uuid(value("connection", "uuid")) != expected_uuid
            or value("connection", "type") not in ("wifi", "802-11-wireless")
            or value("connection", "permissions")
            or not value("connection", "id")
            or value("wifi", "mode", "infrastructure") != "infrastructure"
            or value("wifi", "security") not in ("", "802-11-wireless-security")
            or value("ipv4", "method") not in ("auto", "disabled")
            or value("ipv6", "method") not in ("auto", "disabled", "ignore", "link-local")):
        raise ValueError("unsupported Wi-Fi profile")
    if key_mgmt == "":
        if "wifi-security" in groups or value("wifi", "security"):
            raise ValueError("unsupported Wi-Fi profile")
    else:
        if value("wifi-security", "key-mgmt") != key_mgmt or key_mgmt not in ("wpa-psk", "sae", "owe"):
            raise ValueError("unsupported Wi-Fi profile")
        if value("wifi-security", "psk-flags", "0") != "0":
            raise ValueError("unsupported Wi-Fi profile")
        if value("wifi-security", "auth-alg") not in ("", "open"):
            raise ValueError("unsupported Wi-Fi profile")
        secret = value("wifi-security", "psk")
        if key_mgmt in ("wpa-psk", "sae") and not secret:
            raise ValueError("unsupported Wi-Fi profile")
        if key_mgmt == "owe" and secret:
            raise ValueError("unsupported Wi-Fi profile")


@contextlib.contextmanager
def protected_directory(root, parts=DIRECTORY.parts, *, owner=0, create=False):
    """Traverse only real protected directories, never follow a symlink."""
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.open(root, flags)
    try:
        for part in (None, *parts):
            if part is not None:
                if create and part == DIRECTORY.name:
                    try:
                        os.mkdir(part, 0o700, dir_fd=fd)
                    except FileExistsError:
                        pass
                nextfd = os.open(part, flags, dir_fd=fd)
                os.close(fd)
                fd = nextfd
            metadata = os.fstat(fd)
            if metadata.st_uid != owner or metadata.st_mode & 0o022:
                raise ValueError("unsafe Wi-Fi directory")
        yield fd
    finally:
        os.close(fd)


def _file_identity(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
            st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def secure_read(directory, name, *, owner=0):
    if name in ("", ".", "..") or "/" in name or "\0" in name:
        raise ValueError("unsupported Wi-Fi profile")
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                 dir_fd=directory)
    with os.fdopen(fd, "rb") as source:
        st = os.fstat(fd)
        if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or
                st.st_uid != owner or stat.S_IMODE(st.st_mode) != 0o600
                or not 0 < st.st_size <= MAX_PROFILE):
            raise ValueError("unsafe Wi-Fi keyfile")
        data = source.read(MAX_PROFILE + 1)
        if (len(data) != st.st_size or _file_identity(st) != _file_identity(os.fstat(fd))
                or _file_identity(st) != _file_identity(os.stat(name, dir_fd=directory, follow_symlinks=False))):
            raise ValueError("Wi-Fi profile changed")
        return data


def active_settings():
    """Read non-secret NM settings through the standard system D-Bus API."""
    import dbus
    bus = dbus.SystemBus()

    def properties(path, interface):
        obj = bus.get_object(NM, path, introspect=False)
        return obj.GetAll(interface, dbus_interface="org.freedesktop.DBus.Properties", timeout=5)

    active = properties("/org/freedesktop/NetworkManager", NM)["ActiveConnections"]
    candidates = []
    for path in active:
        props = properties(path, NM+".Connection.Active")
        if props["State"] != 2 or props["Type"] != "802-11-wireless" or props["Vpn"]:
            continue
        setting_path = props["Connection"]
        settings = bus.get_object(NM, setting_path, introspect=False).GetSettings(
            dbus_interface=NM+".Settings.Connection", timeout=5)
        if settings.get("802-11-wireless", {}).get("mode", "infrastructure") == "infrastructure":
            candidates.append((props, setting_path, settings))
    if len(candidates) != 1:
        raise ValueError("no unique active Wi-Fi")
    props, path, settings = candidates[0]
    connection = settings["connection"]
    if (connection["uuid"] != props["Uuid"] or connection.get("permissions")
            or connection.get("type") != "802-11-wireless"
            or "802-1x" in settings):
        raise ValueError("unsupported Wi-Fi profile")
    record = properties(path, NM+".Settings.Connection")
    if record["Unsaved"] or record["Flags"]:
        raise ValueError("unsaved Wi-Fi profile")
    security = settings.get("802-11-wireless-security", {})
    key_mgmt = str(security.get("key-mgmt", ""))
    if security and (key_mgmt not in ("wpa-psk", "sae", "owe") or security.get("psk-flags", 0)):
        raise ValueError("unsupported Wi-Fi security")
    filename = Path(str(record["Filename"]))
    if filename.parent != Path("/") / DIRECTORY or not filename.name.endswith(".nmconnection"):
        raise ValueError("unsupported Wi-Fi keyfile")
    ssid = bytes(settings["802-11-wireless"]["ssid"])
    if not 1 <= len(ssid) <= 32:
        raise ValueError("unsupported Wi-Fi profile")
    return canonical_uuid(connection["uuid"]), filename.name, ssid, key_mgmt


def current_profile():
    """Return a private in-memory snapshot or None. Never expose diagnostics
    containing NetworkManager settings, secret values or source file names.
    """
    try:
        selection = active_settings()
        identity, filename, ssid, key_mgmt = selection
        with protected_directory("/") as directory:
            data = secure_read(directory, filename)
        check_keyfile(data, identity, ssid, key_mgmt)
        if active_settings() != selection:
            return None
        return Profile(identity, data)
    except Exception:
        return None


def install_profile(root, approved):
    """Recheck the precise approved profile; write only to the installed root."""
    if approved is None or current_profile() != approved:
        return False
    try:
        name = "tuxos-live-wifi-" + canonical_uuid(approved.uuid) + ".nmconnection"
        with protected_directory(root, create=True) as directory:
            fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW |
                         os.O_CLOEXEC, 0o600, dir_fd=directory)
            try:
                with os.fdopen(fd, "wb") as target:
                    os.fchmod(target.fileno(), 0o600)
                    os.fchown(target.fileno(), 0, 0)
                    target.write(approved.data)
                    target.flush()
                    os.fsync(target.fileno())
                os.fsync(directory)
            except Exception:
                os.unlink(name, dir_fd=directory)
                return False
        return True
    except Exception:
        # Do not leak filenames or contents into the installer error path.
        return False

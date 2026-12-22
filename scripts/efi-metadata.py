"""Generate review data for a Debian boot pair. Run only on authenticated build inputs."""
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

from cryptography.hazmat.primitives.serialization import Encoding, pkcs7


def digest(data):
    return hashlib.sha256(data).hexdigest()


def section(path, name):
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "section"
        subprocess.run(["objcopy", "--dump-section", f"{name}={target}", path,
                        Path(tmp) / "unused"], check=True)
        return target.read_bytes()


def levels(data):
    rows = data.split(b"\0", 1)[0].decode().splitlines()
    result = {}
    for row in rows:
        name, generation, *_ = row.split(",")
        if not name or name in result or not generation.isdecimal():
            raise ValueError(row)
        result[name] = int(generation)
    if result.pop("sbat") != 1:
        raise ValueError("Unsupported SBAT version")
    return result


def metadata(path):
    raw = path.read_bytes()
    # Read every WIN_CERTIFICATE, including both signatures on a dual-signed shim.
    pe, = struct.unpack_from("<I", raw, 60)
    if raw[pe:pe+6] != b"PE\0\0\x64\x86" or raw[pe+24:pe+26] != b"\x0b\x02":
        raise ValueError("Expected x86-64 PE32+")
    offset, size = struct.unpack_from("<II", raw, pe + 24 + 112 + 4 * 8)
    end = offset + size
    if end != len(raw) or not size:
        raise ValueError("Invalid certificate table")
    certificates = []
    while offset < end:
        length, revision, kind = struct.unpack_from("<IHH", raw, offset)
        if length <= 8 or offset + length > end or revision != 512 or kind != 2:
            raise ValueError("Invalid Authenticode signature")
        certs = pkcs7.load_der_pkcs7_certificates(raw[offset+8:offset+length])
        if not certs:
            raise ValueError("Empty certificate list")
        for cert in certs:
            certificates.append([digest(cert.public_bytes(Encoding.DER)), digest(cert.tbs_certificate_bytes)])
        offset += (length + 7) & ~7
    output = subprocess.check_output(["pesign", "-h", "-d", "sha256", "-i", path], text=True)
    auth, = re.findall(r"\b[0-9a-fA-F]{64}\b", output)
    return dict(sha256=digest(raw), authenticode=auth.lower(), certificates=certificates,
                sbat=levels(section(path, ".sbat")))


def pair(shim, loader):
    policy = section(shim, ".sbatlevel")
    version, auto, latest = struct.unpack_from("<III", policy)
    if version != 0 or not 8 <= auto < latest < len(policy)-4:
        raise ValueError("Unsupported shim policy")
    return dict(shim=metadata(shim), loader=metadata(loader),
                policies=[levels(policy[4+i:]) for i in (auto, latest)])


if __name__ == "__main__":
    print(json.dumps(pair(*map(Path, sys.argv[1:])), indent=2))

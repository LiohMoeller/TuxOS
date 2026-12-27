#!/usr/bin/env python3
"""Verify the current official ISO identity without downloading the large ISO."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from release import REPO, select_release


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify_release(release, folder, fingerprint):
    version, iso = select_release(release)
    base = f"{REPO}/releases/download/{release['tag_name']}"
    require(re.fullmatch(r"[a-f0-9]{64}", fingerprint), "Invalid pinned image certificate")

    def asset(name):
        matches = [a for a in release["assets"] if a["name"] == name]
        require(len(matches) == 1, f"Expected one {name} asset")
        item = matches[0]
        require(item["state"] == "uploaded" and item["size"] > 0 and
                item["browser_download_url"] == f"{base}/{name}" and
                re.fullmatch(r"sha256:[a-f0-9]{64}", item.get("digest") or ""),
                f"Invalid asset identity: {name}")
        return item

    def read(name):
        item = asset(name)
        path = folder / name
        require(path.is_file() and not path.is_symlink(), f"Invalid downloaded {name}")
        data = path.read_bytes()
        require(len(data) == item["size"] and
                "sha256:" + hashlib.sha256(data).hexdigest() == item["digest"],
                f"Downloaded asset does not match GitHub metadata: {name}")
        return data

    manifest = read("SHA256SUMS")
    signature = read("SHA256SUMS.sig")
    pem = read("test.pem")
    require(pem.count(b"-----BEGIN ") == 1, "Ambiguous certificate")
    der = subprocess.check_output(["openssl", "x509", "-outform", "DER"], input=pem)
    require(hashlib.sha256(der).hexdigest() == fingerprint, "Image certificate fingerprint mismatch")
    public_key = subprocess.check_output(
        ["openssl", "x509", "-inform", "DER", "-pubkey", "-noout"], input=der)
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "key.pem").write_bytes(public_key)
        (root / "signature").write_bytes(signature)
        subprocess.run(["openssl", "dgst", "-sha256", "-verify", str(root / "key.pem"),
                        "-signature", str(root / "signature")], input=manifest, check=True,
                       stdout=subprocess.DEVNULL)
    names = {}
    for line in manifest.decode("ascii").splitlines():
        m = re.fullmatch(r"([a-f0-9]{64})  ([A-Za-z0-9._-]+)", line)
        require(m and m[2] not in names, "Malformed or duplicate signed checksum")
        names[m[2]] = m[1]
    require([name for name in names if name.endswith(".iso")] == [iso], "Signed manifest ISO differs")
    require(asset(iso)["digest"] == "sha256:" + names[iso],
            "Published ISO digest differs from signed manifest")
    print(f"PASS: pinned certificate, signed SHA256SUMS and published {iso} digest agree")
    return version, iso


if __name__ == "__main__":
    release = json.loads(Path(sys.argv[1]).read_text())
    pins = dict(line.split("=", 1) for line in Path(sys.argv[3]).read_text().splitlines())
    verify_release(release, Path(sys.argv[2]), pins["IMAGE_CERT_SHA256"])

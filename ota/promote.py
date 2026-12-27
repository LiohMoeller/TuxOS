"""Promote a verified main build in place, preserving earlier downloads and the feed URL."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

REPO = "LiohMoeller/TuxOS"
TAG = "ota-amd64-bls-v1"
FEED = f"https://github.com/{REPO}/releases/download/{TAG}"
PAIR = ("SHA256SUMS", "SHA256SUMS.gpg")
SUFFIXES = ("usr.raw", "verity.raw", "linux", "initrd", "conf")


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def digest(path):
    with path.open("rb") as f:
        return "sha256:" + hashlib.file_digest(f, "sha256").hexdigest()


def api(path, *args):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/{path}", *args]))


def release(tag):
    data = api(f"releases/tags/{tag}")
    require(data["tag_name"] == tag and not data["draft"], "Expected a published release")
    return data


def inventory():
    data = release(TAG)
    require(not data.get("immutable") and data["id"] == 492138931, "Unexpected BLS feed identity")
    pages = json.loads(subprocess.check_output(["gh", "api", "--paginate", "--slurp",
        f"repos/{REPO}/releases/{data['id']}/assets?per_page=100"]))
    return {item["name"]: item for page in pages for item in page}


def check(assets, name, expected):
    item = assets[name]
    require(item["state"] == "uploaded" and item["digest"] == expected, "Wrong release asset: " + name)
    return item["id"]


def fetch(name, dest=None):
    args = ["curl", "--proto", "=https", "--proto-redir", "=https", "--retry", "4",
            "--retry-all-errors", "--max-time", "60", "-fsSL"]
    if dest is None:
        args += ["-I", "-o", os.devnull]
    else:
        args += ["-o", str(dest)]
    subprocess.run([*args, f"{FEED}/{name}"], check=True)


def verify_pair(folder, keyring):
    subprocess.run(["gpgv", "--keyring", str(keyring), str(folder/PAIR[1]), str(folder/PAIR[0])],
                   check=True)


def current_version(folder, assets):
    versions = set()
    files = set()
    for line in (folder/PAIR[0]).read_text("ascii").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  (tuxos_([0-9]{14})\.(.+))", line)
        require(match and match[4] in SUFFIXES and match[2] not in files, "Invalid current manifest")
        versions.add(match[3])
        files.add(match[2])
        check(assets, match[2], "sha256:" + match[1])
    require(len(versions) == 1 and len(files) == len(SUFFIXES), "Incomplete or mixed current feed")
    return versions.pop()


def rename(asset_id, name):
    result = api(f"releases/assets/{asset_id}", "-X", "PATCH", "-f", "name=" + name)
    require(result["id"] == asset_id and result["name"] == name, "Failed to rename " + name)


def switch(before, staged, previous, version, verify):
    # GitHub has no two-file transaction. Only rename known IDs, never delete files.
    # A reader between requests cannot authenticate a mixed pair. Restore on failure.
    ops = [(before[n], n, f"{previous}-{n}") for n in PAIR]
    ops += [(staged[n], f"{version}-{n}", n) for n in reversed(PAIR)]
    started = []
    try:
        for asset_id, src, dst in ops:
            started.append((asset_id, src, dst))
            rename(asset_id, dst)
        verify()
    except BaseException:
        # Handle a lost PATCH response too. Never overwrite a concurrent publication.
        for asset_id, src, dst in reversed(started):
            live = inventory()
            if live.get(dst, {}).get("id") == asset_id and src not in live:
                rename(asset_id, src)
        restored = inventory()
        require(all(restored[n]["id"] == before[n] for n in PAIR), "Check live feed immediately")
        raise


def upload(paths, assets):
    todo = []
    for path in paths:
        require(0 < path.stat().st_size < 2**31, "Invalid asset size")
        if path.name in assets:
            check(assets, path.name, digest(path))
        else:
            todo.append(str(path))
    if todo:
        subprocess.run(["gh", "release", "upload", TAG, "--repo", REPO, *todo], check=True)


def promote(media, ota, keyring, version, tmp, iso_name):
    commit = os.environ["GITHUB_SHA"]
    require(api("branches/main")["commit"]["sha"] == commit, "main has moved")
    iso = release("iso-amd64-" + version)
    require(iso["target_commitish"] == commit, "ISO commit differs")
    iso_assets = {a["name"]: a for a in iso["assets"]}
    require(iso_name in {f"TuxOS-{version}.iso", f"TuxOS-{version[:8]}-{version[8:]}.iso"},
            "ISO filename differs from verified build version")
    for filename in (iso_name, "SHA256SUMS", "SHA256SUMS.sig"):
        check(iso_assets, filename, digest(media/filename))
    old = tmp/"old"
    old.mkdir()
    assets = inventory()
    check(assets, "update-key.gpg", digest(keyring))
    before = {}
    for name in PAIR:
        fetch(name, old/name)
        before[name] = check(assets, name, digest(old/name))
    verify_pair(old, keyring)
    previous = current_version(old, assets)
    if previous == version:
        require(all(digest(old/n) == digest(ota/n) for n in PAIR), "Version collision")
        for ext in SUFFIXES:
            fetch(f"tuxos_{version}.{ext}")
        print("Already published and verified", version)
        return
    require(version > previous, "Refusing a downgrade")
    require(not any(f"{previous}-{n}" in assets for n in PAIR), "Archive name collision")
    resources = [ota/f"tuxos_{version}.{s}" for s in SUFFIXES]
    pending = [tmp/f"{version}-{n}" for n in PAIR]
    for name, dest in zip(PAIR, pending):
        shutil.copyfile(ota/name, dest)
    upload(resources + pending, assets)
    ready = inventory()
    for path in resources:
        check(ready, path.name, digest(path))
        fetch(path.name)
    staged = {n: check(ready, p.name, digest(p)) for n, p in zip(PAIR, pending)}
    require(all(check(ready, n, digest(old/n)) == before[n] for n in PAIR), "Feed changed")
    require(api("branches/main")["commit"]["sha"] == commit, "main has moved")

    def verify_live():
        live = inventory()
        for name in PAIR:
            require(check(live, name, digest(ota/name)) == staged[name], "Manifest changed")
            require(check(live, f"{previous}-{name}", digest(old/name)) == before[name], "Archive changed")
        # A cached redirect for either stable URL can still resolve to the
        # previously signed asset. Only give those exact old bytes extra time.
        # Never declare success using a different URL from the installed clients.
        for attempt in range(61):
            stale = []
            for n in PAIR:
                fetch(n, tmp/n)
                observed = digest(tmp/n)
                if observed != digest(ota/n):
                    require(observed == digest(old/n), "Unexpected public bytes: " + n)
                    stale.append(n)
            if not stale:
                verify_pair(tmp, keyring)
                require(current_version(tmp, live) == version, "Unexpected public version")
                require(api("branches/main")["commit"]["sha"] == commit, "main has moved")
                return
            print("Older signed feed assets still served:", *stale, flush=True)
            if attempt < 60:
                time.sleep(10)
        raise RuntimeError("Public manifests did not converge")

    switch(before, staged, previous, version, verify_live)
    print("Published and verified", FEED, previous, "->", version)


if __name__ == "__main__":
    media, ota, keyring, version, tmp, iso_name = sys.argv[1:]
    promote(Path(media), Path(ota), Path(keyring), version, Path(tmp), iso_name)

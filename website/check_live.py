#!/usr/bin/env python3
"""Fingerprint the tested output and verify the actual HTTPS Pages deployment."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import time
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

ORIGIN = "https://tuxos.spacefun.ch/"


def snapshot(root):
    proof = {}
    for file in sorted(root.rglob("*")):
        if file.is_file() and file.name != ".nojekyll":
            with file.open("rb") as stream:
                proof[file.relative_to(root).as_posix()] = {
                    "size": file.stat().st_size, "sha256": hashlib.file_digest(stream, "sha256").hexdigest()}
    return proof


def match(payload, expected):
    return len(payload) == expected["size"] and hashlib.sha256(payload).hexdigest() == expected["sha256"]


def check_one(path, expected, revision):
    route = path.removesuffix("index.html") if path.endswith("index.html") else path
    url = ORIGIN + quote(route) + "?qa=" + revision
    req = Request(url, headers={"Cache-Control": "no-cache", "Accept-Encoding": "identity",
                               "User-Agent": "TuxOS-Pages-verification"})
    try:
        with urlopen(req, timeout=45) as response:
            actual = urlsplit(response.geturl())
            if response.status != 200 or actual.scheme != "https" or actual.netloc != urlsplit(ORIGIN).netloc:
                return f"unexpected HTTP destination: {response.status} {response.geturl()}"
            payload = response.read(expected["size"] + 1)
        return None if match(payload, expected) else "served bytes differ from tested build"
    except OSError as error:
        return str(error)


def verify(expected, revision, check=check_one, pause=time.sleep):
    required = {"index.html", "site.css", "site.js", "sitemap.xml", "robots.txt",
                *(f"{code}/index.html" for code in ("de","en","fr","it","es","nl","pt","ja"))}
    if not required <= expected.keys():
        raise ValueError("Incomplete website proof")
    pending = dict(expected)
    failures = {}
    # The Pages CDN can take a short time to converge. Re-fetch only files
    # that are not yet exactly the bytes tested before publication.
    for attempt in range(5):
        if attempt:
            pause(5 * 2**(attempt - 1))
        with ThreadPoolExecutor(max_workers=8) as pool:
            files = list(pending)
            results = pool.map(lambda path: check(path, pending[path], revision), files)
            failures = {path: error for path, error in zip(files, results) if error}
        if not failures:
            print(f"PASS: {len(expected)} deployed HTML, metadata and assets match the tested build")
            return
        pending = {path: expected[path] for path in failures}
        print(f"Awaiting {len(pending)} matching deployed files", flush=True)
    raise RuntimeError("Live site differs from tested build: " + json.dumps(failures, ensure_ascii=False))


if __name__ == "__main__":
    if sys.argv[1] == "snapshot":
        Path(sys.argv[3]).write_text(json.dumps(snapshot(Path(sys.argv[2])), indent=2) + "\n")
    elif sys.argv[1] == "verify":
        verify(json.loads(Path(sys.argv[2]).read_text()), sys.argv[3])
    else:
        raise ValueError("Expected snapshot or verify")

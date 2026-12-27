#!/usr/bin/env python3
"""Select one exact ISO and checksum asset from the latest public release."""
import json
import re
import sys
from pathlib import Path

REPO = "https://github.com/LiohMoeller/TuxOS"


def select_release(release):
    match = re.fullmatch(r"iso-amd64-([0-9]{14})", release["tag_name"])
    if not match or release["draft"] is not False or release["prerelease"] is not False:
        raise ValueError("Expected a published AMD64 ISO release")
    version = match[1]
    base = f"{REPO}/releases/download/{release['tag_name']}"
    iso_names = {f"TuxOS-{version}.iso", f"TuxOS-{version[:8]}-{version[8:]}.iso"}

    def uploaded(names):
        return [a["name"] for a in release["assets"]
                if a["name"] in names and a["state"] == "uploaded"
                and a["size"] > 0 and a["browser_download_url"] == f"{base}/{a['name']}"]

    iso = uploaded(iso_names)
    if len(iso) != 1 or uploaded({"SHA256SUMS"}) != ["SHA256SUMS"]:
        raise ValueError("Expected one matching ISO and checksum from the same release")
    return version, iso[0]


if __name__ == "__main__":
    version, asset = select_release(json.loads(Path(sys.argv[1]).read_text()))
    print(f"TUXOS_ISO_VERSION={version}")
    print(f"TUXOS_ISO_ASSET={asset}")

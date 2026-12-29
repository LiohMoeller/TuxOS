"""Fail closed if the Debian hardware support set or printer executables are missing."""
from pathlib import Path
import sys

REQUIRED = [
    "amd64-microcode",
    "cups",
    "cups-backend-bjnp",
    "cups-core-drivers",
    "cups-filters",
    "cups-filters-core-drivers",
    "firmware-amd-graphics",
    "firmware-ast",
    "firmware-ath9k-htc",
    "firmware-atheros",
    "firmware-bnx2",
    "firmware-bnx2x",
    "firmware-brcm80211",
    "firmware-carl9170",
    "firmware-cavium",
    "firmware-cirrus",
    "firmware-intel-graphics",
    "firmware-intel-misc",
    "firmware-intel-sound",
    "firmware-iwlwifi",
    "firmware-libertas",
    "firmware-linux-free",
    "firmware-mediatek",
    "firmware-misc-nonfree",
    "firmware-myricom",
    "firmware-netronome",
    "firmware-netxen",
    "firmware-nvidia-graphics",
    "firmware-qlogic",
    "firmware-realtek",
    "firmware-siano",
    "firmware-sof-signed",
    "firmware-ti-connectivity",
    "firmware-zd1211",
    "foomatic-db-compressed-ppds",
    "foomatic-db-engine",
    "gutenprint-locales",
    "hpijs-ppds",
    "hplip",
    "intel-microcode",
    "ipp-usb",
    "printer-driver-all-enforce",
    "printer-driver-brlaser",
    "printer-driver-c2050",
    "printer-driver-c2esp",
    "printer-driver-cjet",
    "printer-driver-dymo",
    "printer-driver-escpr",
    "printer-driver-foo2zjs",
    "printer-driver-foo2zjs-common",
    "printer-driver-fujixerox",
    "printer-driver-gutenprint",
    "printer-driver-hpcups",
    "printer-driver-hpijs",
    "printer-driver-indexbraille",
    "printer-driver-m2300w",
    "printer-driver-min12xxw",
    "printer-driver-oki",
    "printer-driver-pnm2ppa",
    "printer-driver-postscript-hp",
    "printer-driver-ptouch",
    "printer-driver-pxljr",
    "printer-driver-sag-gdi",
    "printer-driver-splix"
]
# These Debian packages demand the recipient's explicit EULA acceptance.
# Never preseed or bundle them into the unattended public image.
EXCLUDED_EULA = {"firmware-ipw2x00", "firmware-ivtv"}

NEW_FIRMWARE = [
    "firmware-ast",
    "firmware-bnx2",
    "firmware-bnx2x",
    "firmware-cavium",
    "firmware-cirrus",
    "firmware-intel-misc",
    "firmware-libertas",
    "firmware-misc-nonfree",
    "firmware-myricom",
    "firmware-netronome",
    "firmware-netxen",
    "firmware-qlogic",
    "firmware-siano",
    "firmware-ti-connectivity",
    "firmware-zd1211",
    "firmware-linux-free",
    "firmware-carl9170",
    "firmware-ath9k-htc"
]
EXECUTABLES = [
    "usr/lib/cups/filter/rastertobrlaser",
    "usr/lib/cups/filter/c2esp",
    "usr/lib/cups/filter/raster2dymolm",
    "usr/lib/cups/filter/epson-escpr",
    "usr/lib/cups/filter/epson-escpr-wrapper",
    "usr/lib/cups/filter/command2foo2lava-pjl",
    "usr/lib/cups/filter/pdftopdffx",
    "usr/lib/cups/filter/rastertogutenprint.5.3",
    "usr/lib/cups/filter/hpcups",
    "usr/lib/cups/filter/index-braille.sh",
    "usr/lib/cups/filter/rastertookimonochrome",
    "usr/lib/cups/filter/hpps",
    "usr/lib/cups/filter/rastertoptch",
    "usr/lib/cups/filter/rastertosag-gdi",
    "usr/lib/cups/filter/rastertoqpdl",
    "usr/lib/cups/backend/hp",
    "usr/lib/cups/backend/bjnp",
    "usr/sbin/ipp-usb",
    "usr/bin/c2050",
    "usr/bin/cjet",
    "usr/bin/foo2zjs",
    "usr/bin/m2300w",
    "usr/bin/min12xxw",
    "usr/bin/pnm2ppa",
    "usr/bin/ijs_pxljr",
    "usr/bin/hpijs"
]


def check(manifest, root):
    packages = {line.split("\t", 1)[0].split(":", 1)[0] for line in manifest.read_text().splitlines()}
    excluded = sorted(EXCLUDED_EULA & packages)
    if excluded:
        raise ValueError("Firmware requiring individual license acceptance must not be bundled: " + ", ".join(excluded))
    missing = sorted(set(REQUIRED) - packages)
    if missing:
        raise ValueError("Missing Debian hardware support packages: " + ", ".join(missing))
    for path in EXECUTABLES:
        file = root / path
        if not file.is_file() or file.stat().st_size <= 0 or not file.stat().st_mode & 0o111:
            raise ValueError("Missing or non-executable printer helper: " + path)
    # Check real packaged firmware payloads as well as package names.
    info = root / "var/lib/dpkg/info"
    for package in NEW_FIRMWARE:
        manifests = [p for p in (info / (package + ".list"), info / (package + ":amd64.list")) if p.is_file()]
        if len(manifests) != 1:
            raise ValueError("Missing or ambiguous firmware package file list: " + package)
        payloads = [root / path.lstrip("/") for path in manifests[0].read_text().splitlines()
                    if path.startswith(("/usr/lib/firmware/", "/lib/firmware/"))]
        if not any(path.is_file() and path.stat().st_size > 0 for path in payloads):
            raise ValueError("Missing installed firmware payload: " + package)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: check-hardware-support.py PACKAGES.tsv IMAGE_ROOT")
    check(Path(sys.argv[1]), Path(sys.argv[2]))
    print("Debian firmware, microcode, printer package catalog and driver executables verified")

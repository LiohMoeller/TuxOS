#!/usr/bin/python3
"""Synthetic failure injection; only copied to disposable native QA medium."""
from pathlib import Path
import sys
import time

if Path("/sys/class/dmi/id/product_name").read_text().strip() != "TUXOS-CI":
    raise SystemExit("Disposable QA VM required")
runtime = Path("/run/tuxos-printer-drivers")
if len(sys.argv) != 2 or sys.argv[1] not in ("missing", "partial", "failure", "timeout"):
    raise SystemExit("Unknown QA fault")
mode = sys.argv[1]
# Prove the real fixed coordinator cleared both stale paths BEFORE the
# sandboxed preparation starts (never produce a usable synthetic image).
for name in ("tuxos-canon-ij.raw", "status.json"):
    if (runtime / name).exists() or (runtime / name).is_symlink():
        raise SystemExit("Coordinator left stale optional path")
print("QA_PREPARE_FAULT_" + mode, flush=True)
if mode == "missing":
    raise SystemExit(0)  # No status or image despite success exit.
if mode in ("partial", "timeout"):
    (runtime / "tuxos-canon-ij.raw").write_bytes(b"partial QA sentinel")
    leftover = runtime / ".build-qapartial"
    leftover.mkdir(mode=0o700)
    (leftover / "interrupted").write_bytes(b"partial")
if mode == "timeout":
    # Real systemd TimeoutStartSec=45s must terminate this sandboxed
    # oneshot first. Bound the test itself even if timeout handling breaks.
    time.sleep(90)
    raise SystemExit("QA timeout control was not terminated")
raise SystemExit(1)

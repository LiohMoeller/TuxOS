#!/usr/bin/python3
"""Build-time renderer (also used by separate disposable native QA)."""
import importlib.util
from pathlib import Path
import sys

spec = importlib.util.spec_from_file_location("printer_driverctl", Path(__file__).with_name("driverctl.py"))
driverctl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driverctl)
if len(sys.argv) != 3:
    raise SystemExit("Usage: render-dropin.py catalog output")
content = driverctl.static_dropin(driverctl.load_catalog(Path(sys.argv[1])))
if not content:
    raise SystemExit("No qualified adapters")
destination = Path(sys.argv[2])
destination.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
destination.write_text(content)
destination.chmod(0o644)

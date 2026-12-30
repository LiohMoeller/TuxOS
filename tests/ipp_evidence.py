"""Host-only evidence for a real disposable IPP printer."""
from pathlib import Path
import stat
import time

PRINT_HEADERS = (b"%PDF", b"RaS2", b"RaSt", b"RaS3", b"UNIRAST")

def print_documents(spool):
    """Return only qualifying, regular PDF/raster spool files."""
    result = []
    for path in sorted(Path(spool).iterdir()):
        try:
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_size < 100:
                continue
            with path.open("rb") as document:
                header = document.read(8)
        except FileNotFoundError:  # spooling may atomically change the directory
            continue
        if header.startswith(PRINT_HEADERS):
            result.append((path.name, info.st_size))
    return result

def wait_for_print_document(spool, timeout, *, clock=time.monotonic, sleep=time.sleep):
    """Require qualifying bytes to be stable over two consecutive observations."""
    deadline = clock() + timeout
    previous = None
    while clock() < deadline:
        current = print_documents(spool)
        if current and current == previous:
            return current
        previous = current
        sleep(1)
    raise RuntimeError("No stable PDF/raster document reached the disposable IPP printer")

#!/usr/bin/python3
"""Offer recovery exactly once, only to the first account of a new installation."""
import gettext
import os
from pathlib import Path
import pwd
import subprocess
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import backupctl

def main():
    os.umask(0o077)
    if os.getuid() == 0:
        return
    marker = Path("/etc/tuxos-restore-user")
    if not marker.is_file() or marker.read_text().strip() != pwd.getpwuid(os.getuid()).pw_name:
        return
    if backupctl.read("restore-offered.json") or backupctl.read("config.json"):
        return
    backupctl.write("restore-offered.json", {"offered": True})
    tr = gettext.translation("kcm_tuxos_backup", fallback=True).gettext
    result = subprocess.run(["/usr/bin/kdialog", "--title", tr("Backup"),
        "--yes-label", tr("Restore"), "--no-label", tr("Later"), "--yesno",
        tr("Would you like to restore your data from a backup?") + "\n\n" +
        tr("You can open Backup later at any time in System Settings.")], check=False)
    if result.returncode == 0:
        subprocess.Popen(["/usr/bin/kcmshell6", "kcm_tuxos_backup"], start_new_session=True)

if __name__ == "__main__":
    main()

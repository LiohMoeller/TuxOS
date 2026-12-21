# Sid package checks

The CI desktop uses Debian Sid main and non-free-firmware. No Phosh or Experimental archive is required.
Compare installed packages after config/desktop (including the local client) against a fresh
Debian signed index. A match identifies name, version and architecture, not historical download
origin or byte identity. A mirror transition or stale base can fail this check. Rebuild from fresh
metadata and inspect the discrepancy before accepting a new exception. See config/package-exceptions.

The [Debian systemd source](https://tracker.debian.org/pkg/systemd) provides the complete installed
family, including systemd-container for sysupdate. tools/sysupdated copies bless-boot files from
the identical Debian systemd-boot version and builds only the missing D-Bus interface and updatectl
from matching Debian sources. Drop that build when both ship in the installed binary packages.
Do not replace systemd-pull. The QA key is ephemeral. An upgrade between independently signed
test ISOs is not proven by the two-image VM test. Require an upgrade from the actual previous
image under its existing trust chain, home unlock and rollback before OTA promotion.

# Optional printer drivers (candidate)

TuxOS ships Debian's driverless IPP/AirPrint printing and authenticated Debian
printing packages, including Gutenprint, brlaser, ESC/P-R, HP and many others.
Use the existing KDE printer settings first. Third-party proprietary packages
are not included in the ISO, OTA, repository, or CI artifacts.

The Printer Drivers application is currently unprivileged setup guidance.
The production image with no qualified proprietary entries installs no
privileged driver helper, polkit policy, systemd generator or preparation
service. A catalog retaining a withdrawn entry can retain removal-only support. Entries marked **native**
use the packages already in TuxOS; entries marked **discovery** link to the
manufacturer but cannot install. Only entries with exact vendor terms and
provenance, pinned local artifact digests and file manifests, authenticated
host-library witnesses and independently recorded native qualification may be
marked **qualified**. None of the proprietary entries is qualified yet.

A qualified user's own vendor-page download is selected in the graphical
application after their explicit license acceptance. The frontend hashes the
archive, and the authenticated fixed polkit helper independently checks the
bytes. It never runs a vendor installer, Debian postinst, shell hook, apt
transaction, or arbitrary root path. It copies only exact, vendor-specific
approved files with fixed modes, verifies every digest and refuses traversal,
privileged modes, duplicates, unknown files, symlink escape, and replacement of
base files. Package decoding uses an unprivileged process. Proprietary files
stay on the user's machine; no upload, telemetry or automatic download is
performed by TuxOS.

Only the original pinned archives and a root-owned manifest are stored under
`/var/lib/tuxos/printer-drivers/<exact-image-version>/`. At CUPS activation the
bounded preparation service independently checks each archive and file against
the immutable qualified catalog and regenerates a fresh SquashFS image in
`/run/tuxos-printer-drivers/`. A systemd generator includes only compatible
catalog-qualified images in `cups.service` via `ExtensionImages=`; it never
uses mutable disk images as an activation source. The
read-only overlay is private to CUPS and its children; system-wide `/usr`
remains the original signed dm-verity mount. No global systemd-sysext service
is enabled and no signature policy is changed. The extension must refuse a new
OTA image version; the same and still intact previously installed base can
reuse its extension on rollback. The user can re-import on a newer host once
the exact ABI witnesses match. Restart is allowed only without outstanding
print jobs, and a failed restart or missing exact CUPS model identifiers
restores the prior extension state. Previously installed entries are shown
as inactive on a mismatched update or withdrawal and may be removed across
image versions by the authenticated fixed helper.

The disposable native QA medium carries a separate, repository-owned
synthetic PPD package, catalog, and test-only bind mounts. The synthetic
catalog is never included in the production image. QA must exercise real
administrator authorization, CUPS transaction, private namespace, two
independent IPP test deliveries, tamper rejection, OTA disabling, rollback
reactivation, withdrawal and removal. Those checks are not evidence that
any proprietary physical printer is supported.

## Qualification gates

- Confirm actual applicable vendor license allows user's local installation;
  confirm authorized development testing and no incompatible restrictions.
- Verify manufacturer artifact identity/digest, license/source reference,
  exact model support, amd64 architecture (legacy 32-bit requires independent
  ABI validation), all package member types, dependencies and CUPS paths.
- Do not broaden the catalog's independent path boundary; do not run vendor
  maintainer scripts or install generic privileged code.
- Confirm the real KDE printer model list via CUPS, backend/filter execution,
  actual print job and preserved ordinary printing; verify private mount,
  no global /usr changes, removal, restart failure recovery, OTA mismatch and
  rollback. CI uses synthetic controls only; no vendor binary is committed,
  mirrored or published.
- A new catalog entry cannot become installable until these gates pass.

Sources:
- Canon IJ 6.90 official Debian archive and license:
  https://asia.canon/en/support/0101281701 (regional disclaimer limits download;
  Swiss/EU support must be verified for development).
- Brother DCP-J4120DW official LPR/CUPSwrapper listing:
  https://support.brother.com/g/b/downloadlist.aspx?c=gb&lang=en&os=128&prod=dcpj4120dw_eu_as
- Epson ET-2715/ET-2710 family uses free Debian ESC/P-R; see:
  https://packages.debian.org/sid/printer-driver-escpr
- Epson ESC/P-R2 commercial use and redistribution restrictions:
  https://download.ebz.epson.net/la/linux/inkjet_for_linux.html
- systemd private extension mount semantics:
  https://freedesktop.org/software/systemd/man/latest/systemd.exec.html#ExtensionImages=

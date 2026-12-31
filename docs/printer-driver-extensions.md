# Optional printer drivers (candidate)

TuxOS ships Debian's driverless IPP/AirPrint printing and authenticated Debian
printing packages, including Gutenprint, brlaser, ESC/P-R, HP and many others.
Use the existing KDE printer settings first. Third-party proprietary packages
are not included in the ISO, OTA, repository, or CI artifacts.

The Printer Drivers application is currently unprivileged setup guidance.
The production image with no qualified proprietary entries installs no
privileged driver helper, polkit policy, static CUPS drop-in or preparation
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
`/var/lib/tuxos/printer-drivers/<exact-image-version>/`. Both immutable
`VERSION_ID` and `IMAGE_VERSION` must be the same unique fourteen-digit
TuxOS build stamp, as written by `config/desktop`; the cache key, manifest
and sysext release metadata use this version. The exact ABI and archive
witnesses must still match. A new OTA cannot activate an older cache.
Rollback to the exact previously approved image can reuse its pinned
archives only after fresh verification. Removal covers every stored version.

A qualified catalog would generate a **signed static CUPS service drop-in at
image build**, listing only exact qualified image names with optional
`ExtensionImages=-…:ro,nosuid,nodev`. There is no boot generator or dependency
on /var being mounted at generator time. The fixed signed pre-start coordinator
runs on each CUPS activation outside the optional namespace. It never reads or
decodes vendor archives; it quiesces the separately sandboxed preparation
service, removes stale volatile images/status, starts the bounded oneshot and
validates the fresh status and exact output set. If preparation fails, it
must stop the builder and clear all optional mount candidates before allowing
ordinary CUPS to start. If it cannot ensure safe absence (e.g. an unkillable
builder or unremovable runtime path), CUPS startup fails closed rather than
mounting an untrusted image. Normal missing/corrupt/incompatible archive cases
must continue to provide driverless/base printing. The main CUPS process and
children use their own read-only overlay; no global sysext or dm-verity change.
No helper, coordinator, service or static drop-in ships while the production
catalog contains zero qualified or withdrawn adapters.

**Detached design only; not native qualified.** A genuine authenticated
synthetic installation reached the fixed privileged backend but failed before
preparation was scheduled (`status.json` absent). The old state-dependent
generator also reads /var too early for a general systemd boot. The proposed
pre-start lifecycle needs actual installed systemd 263 VM validation including
socket/path activation, manual and automatic restart, failed or killed
preparation, partial raw output, stale output, ordinary print on failure,
actual extension-backed CUPS namespace, independent real IPP documents,
tamper, OTA disable, rollback and removal. A static parser or mock test is not
evidence of runtime correctness. The detached native test plan now logs the
installed systemd and cups-daemon package versions and actual packaged unit;
kills only the verified cupsd PID inside the disposable VM, requires the
packaged Restart=on-failure policy and increased NRestarts, and holds the
old raw/status inodes via QA hard links to prove fresh reconstruction.
Missing status, partial raw plus leftover build directory, failed builder
exit, and a sleeping partial builder that the actual systemd 45-second
TimeoutStartSec must terminate are injected through a separate QA-only
prepare-service drop-in. The timeout requires the real unit's timeout
journal evidence and quiescent state, not a simulated error exit. Each
fault seeds stale paths atomically, verifies ordinary CUPS and the absent
extension, then requires an independent actual IPP document at the host.
Recovery requires a new private extension and another independent print.
No fault controls or extra spool services are included in the product.
The previous candidate's package log identified systemd 263-1+b1 and
cups-daemon 2.4.21-2. The corresponding official Debian
[cups-daemon package](https://deb.debian.org/debian/pool/main/c/cups/cups-daemon_2.4.21-2_amd64.deb)
contains the inherited Restart=on-failure policy, Requires=cups.socket,
After=network.target nss-user-lookup.target time-set.target nslcd.service
and no ExecStartPre. This is static dependency evidence, not execution
proof. The QA guest records its actual package versions and unit each run.
The preparation unit's start/stop bounds are 45/10 seconds. The coordinator's
initial stop/show (12+5), start (50), possible post-start show (5) and
failure stop/show (12+5) total at most 89 seconds of systemctl waits; the
signed CUPS drop-in's 120-second start bound leaves time for local cleanup
and scheduler startup. The host's 420-second stage bound includes native
model queries and print delivery. If cleanup or quiescence cannot complete
safely inside the bound, the CUPS start fails rather than mounting stale
optional bytes. Freshness compares device+inode with the old QA hard links
kept alive on the same root-owned runtime filesystem; stale fault files are
atomically replaced, not truncated while mounted. The coordinator rejects
symlinked state directories, unlinks raw/status symlink entries without
following them and removes only bounded root-owned fixed-pattern build trees.

Primary systemd references:
- https://www.freedesktop.org/software/systemd/man/latest/systemd.generator.html
  (generators run before nonessential /var; read-only sandbox)
- https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html
  (optional paths; service-private ExtensionImages; per-process mount namespace)
- https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html
  (ExecStartPre and the + prefix; only the fixed trusted coordinator bypasses
  CUPS's namespace, not the prepare service or CUPS/filter processes)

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

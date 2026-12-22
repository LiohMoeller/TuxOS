# TuxOS encrypted user management

A separate Plasma 6 KCM (no fork) for systemd-homed users. It lives in the
same System Settings category as the upstream KCM. The image installs the
replacement alongside a local dpkg diversion of Debian's incompatible KCM
plugin and desktop entry outside their discovery paths, so OTA and rollback
can enable/disable the replacement together without a KDE fork.

- New accounts always use LUKS2, normal users by default. Administrator
  accounts receive sudo group membership. All privileged changes still go
  through the upstream home1 daemon and its interactive Polkit policy.
- Creation and password changes use sensitive sd-bus messages. No password
  command-line parameters, environment variables, logs, root GUI or helper
  with blanket authorization. Password changes require the existing credential.
- Removal is explicit and only for inactive accounts; the current user and
  the last recognized administrator cannot be removed by the KCM.
- Own-user pictures can be selected from Plasma's installed avatar collection
  or a local PNG/JPEG/WebP. Images are normalized to PNG, then the upstream
  homectl avatar API manages the signed record and blob directory.
  Avatar blobs are public by design; the rest of the home stays encrypted.
- Scope: homed accounts only; no automatic login, migration of classic accounts,
  or fingerprint management. Changing roles after creation is not implemented.
  AccountsService is synchronized via its existing policy-controlled D-Bus API when available; failure is surfaced without losing the homed avatar. The greeter must be verified in the guest.

The build adds no developer libraries to the OS image. The replacement is
release-gated on compiling and loading in Sid, legacy-module discovery exclusion, and
the installed-guest lifecycle probe. The Secure Boot VirtIO run loads the actual
KCM plugin as the installed administrator, uses the real Plasma Polkit agent,
creates a standard LUKS2 home, changes its password, verifies a PAM login and
avatar synchronization/persistence, denies an unprivileged action and removes
the test account. The helper and credential channel are disposable QA fixtures,
never release content. Do not merge a draft solely on
source-policy tests.

# Personal data backup / Datensicherung

TuxOS system image rollback restores the operating system, not personal files.
The optional **Backup** module in System Settings uses the Debian packages
Restic and rclone. It runs as the signed-in user without root privileges.

## Create or connect a backup

Choose a Nextcloud server (HTTPS, username, an app password created under
Personal settings → Security, and a new backup folder), or select an existing
directory on an external drive. Choose a separate backup encryption password.
Keep this password somewhere safe outside the computer; it cannot be recovered
by TuxOS. On a new installation, the first login offers to connect an existing
backup. Choosing Later closes the offer and you can open Backup in System
Settings at any time.

You can start a backup manually or opt in to daily or weekly automatic backups.
Missed calendar timer runs are caught up when the user session starts again.
Cloud backups default to unmetered connections only. An automatic backup
deferred because the connection is unavailable or metered is retried at
15-minute intervals while the schedule is enabled. Local backups never require a
network connection. A manual cloud backup respects the same connection setting.

The backup contains the personal home, excluding the cache, trash, active
homed identity metadata, recovered copies and backup credentials. Installed
Flatpak programs, runtimes and repository objects are excluded; personal
Flatpak app data and overrides are kept. Downloads can be excluded explicitly
using the localised XDG Downloads directory. Versions are kept without limit
by default. You can explicitly choose 7, 14, 30 or 90 days. Restic removes old
snapshots of this product, host and home only after a new successful backup,
preserving at least the newest snapshot, and then prunes unreferenced data.
Changing the setting never deletes anything immediately. Nextcloud may retain
its own trash according to the server’s policy; TuxOS never empties it.

## Restore

Connect the existing repository with its original encryption password (and,
for Nextcloud, the correct server/account/app-password and folder). Select a
snapshot date, browse its folders, or select the complete backup. Restic
verifies the restored files and writes each restoration to a **new** directory
under `~/TuxOS-Recovered/`. Nothing in the active home is overwritten.
You can review and copy the restored files using Dolphin. For a complete
backup, an optional checkbox reinstalls the saved Flatpak apps. The backup
records app references and their public repository origins rather than copying
programs. Only missing apps from already configured, signed HTTPS sources
matching the saved origin are installed; unavailable or changed sources are
reported and are never silently added. App data remains in the separate recovery
directory until you choose to copy it back.

The local access credentials are stored in a private 0600 configuration file in
the user's encrypted home so unattended user-session backups can run. They are
excluded from the backup. The remote repository uses Restic encryption; the
Nextcloud app password is independently revocable. Always retain a separate
copy of the encryption password.

## Validation

The automated backend tests create disposable local and TLS WebDAV repositories,
write multiple versions, browse snapshots, recover exact files and verify that
the current home is unchanged. The TLS WebDAV server is a test double, not a
live Nextcloud instance.

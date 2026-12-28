# CUPS administrator role

TuxOS uses its existing `sudo` administrator group for CUPS' standard
`SystemGroup` authorization, alongside Debian's `root` and `lpadmin`.
The root account remains locked, CUPS/PAM authentication and ordinary-user
authorization rules remain unchanged, and PackageKit remains masked.

Fresh images configure this before installation. For signed OTA from earlier
images, `tuxos-cups-admin-migrate.service` is a conditional one-shot only:
it migrates the byte-identical CUPS vendor default (or an explicitly known
previous Debian vendor hash) and leaves any local customisation unchanged.
A persistent completion marker records success or intentional preservation;
I/O and unsafe-file failures do not record completion.

No recurring timer or per-login repair is installed. Remove the compatibility
unit, marker handling and historical checksum once direct OTA from pre-fix
TuxOS releases is no longer supported. Preserve the fresh-image admin role.

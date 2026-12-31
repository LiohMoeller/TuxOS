# Hardwaretreiber – Entwicklungsstand

This native Kirigami KCM appears in Plasma System Settings under Connected Devices.
It reads observed PCI and USB interfaces, kernel driver bindings, the virtualization
identifier and CUPS queues. The existing Printers KCM is unchanged. A configured
queue is not a claim that a physical printer or specific driver was detected.

In this prototype all choices are informational. Known NVIDIA and Broadcom PCI
examples are discovery-only (no install). The exact source lists are documented
in the probe. Nouveau/free drivers remain the default; a VirtualBox guest is
detected only from the running OS, never from its host. Live sessions cannot
install anything. No packages, privileges, kernel configuration, module loading,
EFI variables, signing keys, or initramfs are modified.

The separate Dev workflow builds and opens the genuine KCM from ordinary System
Settings in a disposable Debian Sid desktop session, with the standard TuxOS
BreezeDark theme, using real observed inventory. It is not an installed signed
TuxOS VM or a hardware qualification. Synthetic sysfs exists only in unit tests,
never in screenshot capture. Native installation, MOK, ABI and OTA/rollback
gates remain explicitly unqualified.

# Debian Secure Boot bei Neuinstallationen

## Status und Freigabegrenze

Der Test in `tools/debian-boot-probe` ist vom ISO-Build getrennt.
Ein grüner Lauf bedeutet, dass zwei verschiedene externe, unsignierte
Initramfs-Dateien mit entsprechend geänderten Parametern ausgeführt wurden.
Damit ist dieser Startpfad für die TuxOS-Freigabe ungeeignet.
Ein Fehler oder Timeout beweist keine erfolgreiche Abwehr.

Der Test verwendet die jeweils von Sid angebotenen amd64-Pakete
`shim-signed`, `systemd-boot-efi-amd64-signed` und das konkrete signierte
Kernelpaket aus den Abhängigkeiten von `linux-image-amd64`.
Er startet für jeden Durchlauf mit einer frischen Kopie von OVMF_VARS_4M.ms.fd.
Die Gastprüfung liest SecureBoot, SetupMode und LoaderInfo aus efivarfs.
Die Paketversionen, Hashes und SBAT-Daten im Log dienen der Diagnose.
Der Lauf prüft weder alle realen dbx-Stände noch die TuxOS-ISO.

[CI-Lauf 50901391831](https://github.com/LiohMoeller/TuxOS/actions/runs/50901391831)
am 21. Dezember 2026 bestätigte beide Varianten mit SecureBoot=1,
SetupMode=0 und aktivem Kernel-Lockdown. Beide Durchläufe verwendeten
denselben Kernel und dieselben EFI-Binärdateien.

## Warum der bestehende Pfad vorerst erhalten bleibt

* Live signiert `live/optical` ein eigenes GRUB-Abbild mit eingebettetem
  Hash des Live-UKI. Debian-GRUB enthält diese TuxOS-spezifische Bindung nicht.
* Installiert kopiert `installer/backend` Shim als EFI/BOOT/BOOTX64.EFI
  und systemd-boot unter dem von Shim erwarteten Namen grubx64.efi.
  Das versionierte UKI unter EFI/Linux enthält die Slotkennung und den
  Verity-Root-Hash. Das Ersetzen allein des Bootmanagers legitimiert das
  von `scripts/pack` erzeugte UKI nicht.
* Die OpenPGP-Prüfung beim Download deckt Manipulationen an der ESP
  nach der Installation nicht ab. Ein frei ersetzbarer Root-Hash würde
  auch den Austausch von System und passendem Hashbaum erlauben.

Für eine Freigabe ohne MOK muss eine bereits akzeptierte Signatur das
gesamte UKI oder einen Prüfer mit fest gebundenem TuxOS-Vertrauensanker
abdecken. Diese Bindung muss vor der Ausführung des Initramfs greifen.
Eine Prüfroutine im austauschbaren Initramfs genügt nicht.

Erst danach kommen Neuinstallationen mit einem separaten Feed und
eigenen Transfer-Mustern infrage. Keine neue Architektur in das bisherige
signierte Manifest aufnehmen. Vor Veröffentlichung müssen Live-Start,
Installation, beide Slots, Bootzählung und Rückkehr zum Vorgänger mit
unverändertem Firmware-Vertrauensspeicher nachgewiesen werden.

[Debian Secure Boot](https://wiki.debian.org/SecureBoot)
· [Debian UKI](https://wiki.debian.org/UKI)
· [Bisherige Sicherheitsarchitektur](security.md)

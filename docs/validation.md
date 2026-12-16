# Testnachweise

| Bereich | Ergebnis | Nachweis |
| --- | --- | --- |
| Sid-Verzeichnisbaum | Plasma Desktop 6.7.4, Plasma Login Manager 6.7.4, systemd 263~rc3, AMD64 | [Build](https://github.com/LiohMoeller/TuxOS/actions/runs/49803086761) |
| Gemeinsame Netzwerklogik | Tuxupdate PR 1 auf AMD64 und ARM64 kompiliert, als Debian-Paket gebaut und gestartet | [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate/actions/runs/49804383021) |
| Flatpak | Einrichtung und GPG-Schlüssel in zwei isolierten Testverzeichnissen, ohne Netzwerk. Erneuter Start und bewusstes Entfernen geprüft | [CI](https://github.com/LiohMoeller/TuxOS/actions/runs/49811220613) |
| Installer | Zehn Tests, einschliesslich Laufwerkstausch, CH-Layout, Eingabeprüfung und fehlender Zustimmung. Zusätzlich Qt Quick mit acht Sprachen, zwei Fenstergrössen und maskierten Feldern | [CI](https://github.com/LiohMoeller/TuxOS/actions/runs/49813888081) |
| Transfer | Zwei kleine SquashFS-Systemstände. Fehlende und ungültige Signatur sowie beschädigtes Objekt abgewiesen. Bereinigung, neuer Bezug und Offlineaktivierung erfolgreich | [Dateitest](https://github.com/LiohMoeller/TuxOS/actions/runs/49807661726) |
| Live-Desktop | UEFI-Boot unter OVMF, Plasma Login Manager, Live-Autologin, KWin, Wayland, Plasma-Shell, Netzwerkroute und der sichtbare Installer. Die Sprachaufnahmen stammen aus diesem Gast. Der Lauf scheiterte später beim Mounten. | [20261216134600](https://github.com/LiohMoeller/TuxOS/actions/runs/49811004150) |
| Installation | 64-GiB-VirtIO-Platte, Partitionierung, SHA- und Signaturprüfung, Verity-Rücklesen, Home-Erzeugung und LUKS2-Prüfung der inneren Partition, EFI-Dateien, Synchronisation und Aushängen erfolgreich. Das anschliessende ACPI-Ausschalten der Live-VM lief in eine Zeitüberschreitung. | [20261216140152](https://github.com/LiohMoeller/TuxOS/actions/runs/49814198026) |
| Kaltstart ohne ISO | Frische OVMF-Instanz. systemd-boot startete von der installierten Platte. Aktive dm-verity-Prüfung über vda2 und vda3, schreibgeschütztes /usr, LUKS2-Container, tmpfs auf /tmp, maskiertes PackageKit und Konto am Plasma Login Manager bestätigt. In diesem Lauf konnte die Sitzung nicht geöffnet werden. | [20261216144024](https://github.com/LiohMoeller/TuxOS/actions/runs/49822185964) |

![Abschluss des Installers vor dem Test des eigenständigen Starts](screenshots/TuxOS-20261216140152-installed.png)

![Offizieller Plasma Login Manager nach dem Start von der installierten SSD](screenshots/TuxOS-20261216144024-greeter.png)

Die Screenshots stammen aus dem QEMU-Monitor. Sie wurden ohne inhaltliche Bearbeitung von PPM nach PNG konvertiert. Das Installationsbild belegt den Abschluss des Assistenten. Für den eigenständigen Betrieb zählt der gesonderte Test in einer zweiten VM ohne CD-Laufwerk.

## Abnahme auf realer Hardware

Vor einer Freigabe sind UEFI-Start von USB, NVMe und SATA, mehrere Monitore mit gemischter Skalierung, Suspend und Resume, Touchpad, Funktionstasten, Kamera, Mikrofon, Lautsprecher, WLAN, VPN, KWallet, Bluetooth-Kopplung, Drucker, Scanner, Akkubetrieb und fwupd an realen Geräten zu testen. Separat zu prüfen sind Secure Boot mit eigenen eingeschriebenen Schlüsseln, Schlüsselwechsel und das Verhalten mit Werksschlüsseln. Destruktive Installationstests gehören ausschliesslich in die virtuelle Umgebung.

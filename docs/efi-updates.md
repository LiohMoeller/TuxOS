# Startdateien über Tuxupdate pflegen

Auf einem bereits über den Kanal `ota-amd64-bls-v1` installierten TuxOS genügt
ein normales Systemupdate. Die Neuinstallation für den früheren Wechsel von UKI
auf BLS betrifft diese Nachrüstung nicht. Auf einer externen SSD muss das Laufwerk
bis zum vollständigen Ausschalten angeschlossen bleiben.

Wenn die Dateien auf der EFI-Systempartition (ESP) bereits aktuell sind, bleibt
der Startpfad unverändert. TuxOS legt beim ersten bestätigten Start eine geprüfte
Reservekopie an. Bei späteren Änderungen kann ein weiterer Neustart nötig sein.
Das System startet nie eigenständig neu.

## Was der Build prüft

Das schreibgeschützte `/usr` enthält den Dienst, seine Aktivierung, die beiden
von Debian gelieferten EFI-Dateien und das automatisch erzeugte `efi/pairs.json`.
Es ist Teil des regulären signierten OTA-Satzes. Bestehende Systeme benötigen
keinen Eintrag in `/etc`, keine Paketinstallation und keinen neuen Transfer.

Der Build bezieht die Dateien über authentifizierte Debian-Paketindizes. Er ermittelt
Dateihashes, Authenticode-Digests, Zertifikat- und TBS-Fingerabdrücke sowie
SBAT-Generationen und beide eingebetteten Shim-Richtlinien aus den Binärdateien.
Der vorhandene TuxOS-Vertrauensanker prüft die Herkunft früherer Versionen.
Der Build liest deren Metadaten aus dem verifizierten Systemabbild des Kanals.
Beim ersten Übergang stammen sie aus der signierten Kanal-ISO. Ein fehlgeschlagener
Abruf oder eine ungültige Signatur bricht den Build ab. Die ESP liefert keine
Referenzprüfsummen.

## Ablauf nach einem bestätigten Systemstart

1. Der Dienst vergleicht die von systemd-boot gemeldete Partitions-ID, die
   eingehängte ESP, die Systempartition und die Geräte der Verity-Abbildung.
   Bei unbekannten Startdateien oder mehrdeutiger Zuordnung stoppt er.
2. Er prüft die Firmware-Datenbanken db und dbx sowie die aktuelle und die
   eingebetteten SBAT-Richtlinien für den bisherigen und den neuen Startpfad.
   Eine gesperrte Komponente, eine fehlende passende CA bei aktivem Secure Boot
   oder ein unbekanntes Sperrlistenformat verhindert die automatische Umschaltung.
3. Er hält die Paare in separaten Verzeichnissen unter `EFI/TuxOS/boot-*` vor.
   Die BLS-Einträge, Kernel und Initramfs beider Systemversionen bleiben unberührt.
4. Auf unterstützten internen Laufwerken erhält der Kandidat einen eigenen
   temporären UEFI-Eintrag. `BootNext` löst beim nächsten Neustart einen einzigen
   Test aus. Ein bereits gesetztes BootNext hat Vorrang. Erst nach Prüfung von
   BootCurrent, Partitions-ID, Ladepfad und erfolgreichem Systemstart wird der
   Standardpfad nachgeführt. Ein gescheiterter Versuch wird nicht in einer Schleife
   wiederholt. TuxOS schreibt keine neue BootOrder.
5. Auf USB-Laufwerken nutzt TuxOS ausschliesslich den portablen Pfad
   `EFI/BOOT/BOOTX64.EFI` mit systemd-boot als `grubx64.efi`. Es gibt keinen
   NVRAM-Teststart. Die betroffene Datei wird zunächst im selben Verzeichnis
   geschrieben, synchronisiert, geprüft und umbenannt. Der nächste Start
   bestätigt den portablen Pfad.
6. Erst nach einem bestätigten Start über den Standardpfad entfernt der Dienst
   veraltete, eindeutig erkannte Reservekopien. Er behält das aktuelle Paar und
   höchstens einen zulässigen Vorgänger. Fremde Verzeichnisse bleiben erhalten.

Auf FAT gibt es keine atomare Transaktion über zwei Dateien. Pro Start wird
deshalb höchstens eine der beiden aktiven Dateien ersetzt. Wenn sich beide
ändern, muss eine passende Zwischenkombination bereits signiert veröffentlicht
worden sein. Fehlt sie, wird der Übergang angehalten. Für eine solche Änderung
zuerst ein kompatibles Zwischenrelease qualifizieren.

## Diagnose und Reparatur

Bei einer Warnung im Desktop zunächst den Dienst prüfen. Vor einem
Sperrlistenupdate müssen auch weitere Systeme und Rettungsmedien kompatibel sein.

```sh
systemctl status tuxos-efi-update.service
journalctl -b -u tuxos-efi-update.service
bootctl status
```

Der Dienst schreibt keine Firmware-Schlüssel, keine dbx und keine SBAT-Variablen.
Shim selbst kann beim Booten Richtlinien aktualisieren. Firmware-Updates über
fwupd und Änderungen durch andere Betriebssysteme bleiben eigenständig.
Die Prüfung ersetzt weder Secure Boot noch die Firmware-Prüfung. Eine alte
Kopie auf der ESP kann von der Firmware gesperrt werden oder ein dbx-Update
blockieren. Die Prüfung von fwupd darf nicht übergangen werden.

Wenn der Rechner vor systemd-boot stehenbleibt, greift der A/B-Zähler noch
nicht. Bei einem Hänger kann ein manueller Neustart erforderlich sein. Bei
einem beschädigten USB-Fallback besteht keine Garantie für einen automatischen
Rückfall. Halte eine aktuell signierte und geprüfte Live-ISO bereit.

Im Live-System zeigt `lsblk -o PATH,MODEL,SERIAL,TRAN,PARTLABEL,PARTUUID,MOUNTPOINTS`
die Laufwerke an. Nur die eindeutig identifizierte TUXOS_ESP des Zielsystems
schreibbar einhängen. Die übrigen Partitionen dieses Laufwerks müssen ausgehängt
sein. Nach Prüfung von Modell, Seriennummer und Partitions-ID den Einhängepunkt
und die vollständige PARTUUID angeben.

```sh
sudo /usr/bin/python3 -I /usr/lib/tuxos/efi_update.py --repair "$EINHAENGEPUNKT" "$ESP_PARTUUID"
```

Die Reparatur stellt fehlende oder bekannte TuxOS-Startdateien aus dem
Live-System wieder her und ändert keine Bootreihenfolge. Sie überschreibt
keine unbekannten EFI-Dateien und rekonstruiert keine verlorenen Systemslots.
Nach Abschluss die ESP sauber aushängen und ohne Live-Medium neu starten.

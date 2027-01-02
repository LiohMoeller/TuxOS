# Sicherheitsmodell im Entwicklungszweig

Der Alpha-Installer erlaubt auch geeignete physische AMD64-UEFI-Ziellaufwerke.
Er löscht das ausgewählte Laufwerk vollständig; nutze zuerst einen separaten
Testrechner und ziehe nicht benötigte Laufwerke ab. Er schliesst das
Live-Medium, belegte und schreibgeschützte Laufwerke aus, prüft die stabile
Laufwerksidentität, verlangt eine unabhängige Bestätigung über eine root-eigene
grafische virtuelle Konsole (direktes Qt/KMS, ohne Verbindung zur Plasma-Sitzung) und reserviert das Ziel gegen konkurrierende UDisks-Zugriffe.
Diese Massnahmen sind keine Garantie gegen alle Hotplug-Rennen oder Fehler
auf ungetesteter Hardware. Automatisierte Testinstallationen bleiben auf
explizit gekennzeichnete, virtuelle QA-Medien beschränkt und sind in der
öffentlichen ISO nicht enthalten.

## Daten bei ausgeschaltetem Rechner

| Bereich | Aktueller Schutz und verbleibendes Risiko |
| --- | --- |
| Persönliche Dokumente, Benutzer-Flatpaks, Browserprofil, KWallet und persönliche SSH-Schlüssel | Liegen bei bestimmungsgemässer Nutzung im Home-Image. Eine aktive oder lediglich gesperrte Sitzung kann das Image weiterhin offen halten. |
| SSH-Server | Standardmässig ausgeschaltet; nur lokale, bewusste Aktivierung. Standardkonfiguration erlaubt öffentliche Schlüssel, keine Root- oder Passwort-Anmeldung. Individuelle Host-Schlüssel liegen unter /etc/ssh ausserhalb des verschlüsselten Homes. |
| WLAN und VPN | Bevorzuge persönliche Verbindungen mit KWallet. Systemweite Profile unter /etc/NetworkManager können auf der unverschlüsselten Wurzel liegen. Keine Garantie für alle VPN-Plugins. |
| Bluetooth | Kopplungsschlüssel unter /var/lib/bluetooth bleiben ausserhalb von Home. |
| Druck und Scan | CUPS soll abgeschlossene Aufträge und Historie verwerfen. Ausstehende Dateien im Spool und Geräteinformationen können erhalten bleiben. |
| Journal, Fehler und temporäre Daten | journald flüchtig und auf 32 MiB begrenzt, Core-Speicherung und gewöhnliche Core-Limits deaktiviert. /tmp und /var/tmp liegen im RAM. Anwendungen können selbst an anderen Orten protokollieren. |
| Swap und Energie | ZRAM ohne Swap-Partition. Ruhezustand und hybride Varianten sind deaktiviert. Suspend hält Klartext und Schlüssel im RAM. |
| Benutzerverwaltung | Home-Metadaten und lokales Signaturmaterial liegen ausserhalb von Home. Der Rechnername, Kontonamen und weitere Metadaten sind sichtbar. Root und aktive Malware sind ausserhalb des Schutzversprechens. |

Nutze für Passwortänderungen zunächst homectl. Das Aktualisieren eines lokalen Unix-Passworthashes wäre kein Ersatz für das Ändern der LUKS-Zugangsdaten. KWallet kann ein separates Passwort benötigen. Ein neu erzeugter Schlüssel ersetzt keine Sicherung eines bestehenden Homes. Bewahre eine getestete, verschlüsselte Sicherung ausserhalb des Geräts auf. Tests für Benutzerwechsel, letzte Abmeldung, Bildschirmsperre, sudo, Wiederherstellung und erneute Anmeldung stehen im Abnahmeplan.

## Start und Signaturen

Auf dem Live-Medium lädt Debian Shim den signierten Debian-GRUB für optische Medien.
Der kleine EFI-Bereich enthält keine Kopie von Kernel und Initramfs. GRUB lädt
beide direkt vom Installationsmedium. Auf der installierten Platte übernimmt
systemd-boot die Auswahl der Systemversion.
Die Firmware muss der Microsoft-UEFI-CA des Debian-Shim vertrauen. Auf der SSD lädt Shim das
Debian-signierte systemd-boot unter dem erwarteten Namen `EFI/BOOT/grubx64.efi`.
systemd-boot lädt den signierten Debian-Kernel. TuxOS registriert keine eigenen
Schlüssel. Bei internen Laufwerken kann ein einmaliger UEFI-Teststart über
BootNext erfolgen. Auf USB-Laufwerken bleibt die Bootreihenfolge des Rechners unberührt. Ein widerrufener Loader oder
eine fehlende CA kann den Start verhindern.

### Grenzen des Schutzes

Das separate Initramfs und die Startparameter einschliesslich des Verity-Root-Hashes
sind durch die Kernelsignatur nicht geschützt. Wer die ESP verändern kann, kann
frühen Code austauschen, die Prüfung umgehen oder das Anmeldepasswort abfangen.
dm-verity überprüft das System gegen den jeweils übergebenen Hash. Es schützt
bei unverändertem Startpfad vor beschädigten Systemblöcken. Auch die persistenten
Daten unter /etc und /var liegen ausserhalb des geprüften /usr.

Prüfe das signierte ISO vor dem Schreiben mit einem unabhängig bestätigten
Zertifikat. Im Installer liegt der Prüfschlüssel im Initramfs. Diese Prüfung allein
belegt daher nicht die Herkunft eines ausgetauschten Mediums. Die getrennten
TuxOS-Schlüssel für Medienmanifest und OpenPGP-Updates dienen der Verteilung.
Sie werden über [ota/setup.sh](../ota/setup.sh) eingerichtet und bei Freigaben
gegen die hinterlegten Fingerabdrücke geprüft. PR-Builds verwenden Wegwerfschlüssel.

### Neuinstallation

Für den Wechsel von UKI-Installationen ist eine Neuinstallation erforderlich.
Der neue Kanal `ota-amd64-bls-v1` liefert keine UKIs. Der alte Kanal bleibt getrennt.
Der vorhandene Transfer für /usr liefert die signierten EFI-Komponenten
und den Dienst zur [Pflege und Reparatur der Startdateien](efi-updates.md).
Bestehende BLS-Installationen erhalten ihn über Tuxupdate. Vor einem
Firmware- oder Sperrlistenupdate die Kompatibilität beider Bootstufen prüfen.

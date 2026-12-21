# Sicherheitsmodell im Entwicklungszweig

Der Alpha-Installer erlaubt auch geeignete physische AMD64-UEFI-Ziellaufwerke.
Er löscht das ausgewählte Laufwerk vollständig; nutze zuerst einen separaten
Testrechner und ziehe nicht benötigte Laufwerke ab. Er schliesst das
Live-Medium, belegte und schreibgeschützte Laufwerke aus, prüft die stabile
Laufwerksidentität, verlangt eine unabhängige Bestätigung über eine root-eigene
virtuelle Konsole und reserviert das Ziel gegen konkurrierende UDisks-Zugriffe.
Diese Massnahmen sind keine Garantie gegen alle Hotplug-Rennen oder Fehler
auf ungetesteter Hardware. Automatisierte Testinstallationen bleiben auf
explizit gekennzeichnete, virtuelle QA-Medien beschränkt und sind in der
öffentlichen ISO nicht enthalten.

## Daten bei ausgeschaltetem Rechner

| Bereich | Aktueller Schutz und verbleibendes Risiko |
| --- | --- |
| Persönliche Dokumente, Benutzer-Flatpaks, Browserprofil, KWallet und persönliche SSH-Schlüssel | Liegen bei bestimmungsgemässer Nutzung im Home-Image. Eine aktive oder lediglich gesperrte Sitzung kann das Image weiterhin offen halten. |
| WLAN und VPN | Bevorzuge persönliche Verbindungen mit KWallet. Systemweite Profile unter /etc/NetworkManager können auf der unverschlüsselten Wurzel liegen. Keine Garantie für alle VPN-Plugins. |
| Bluetooth | Kopplungsschlüssel unter /var/lib/bluetooth bleiben ausserhalb von Home. |
| Druck und Scan | CUPS soll abgeschlossene Aufträge und Historie verwerfen. Ausstehende Dateien im Spool und Geräteinformationen können erhalten bleiben. |
| Journal, Fehler und temporäre Daten | journald flüchtig und auf 32 MiB begrenzt, Core-Speicherung und gewöhnliche Core-Limits deaktiviert. /tmp und /var/tmp liegen im RAM. Anwendungen können selbst an anderen Orten protokollieren. |
| Swap und Energie | ZRAM ohne Swap-Partition. Ruhezustand und hybride Varianten sind deaktiviert. Suspend hält Klartext und Schlüssel im RAM. |
| Benutzerverwaltung | Home-Metadaten und lokales Signaturmaterial liegen ausserhalb von Home. Der Rechnername, Kontonamen und weitere Metadaten sind sichtbar. Root und aktive Malware sind ausserhalb des Schutzversprechens. |

Nutze für Passwortänderungen zunächst homectl. Das Aktualisieren eines lokalen Unix-Passworthashes wäre kein Ersatz für das Ändern der LUKS-Zugangsdaten. KWallet kann ein separates Passwort benötigen. Ein neu erzeugter Schlüssel ersetzt keine Sicherung eines bestehenden Homes. Bewahre eine getestete, verschlüsselte Sicherung ausserhalb des Geräts auf. Tests für Benutzerwechsel, letzte Abmeldung, Bildschirmsperre, sudo, Wiederherstellung und erneute Anmeldung stehen im Abnahmeplan.

## Start und Signaturen

Normale CI erzeugt kurzlebige, getrennte Schlüssel für EFI und das GPG-Manifest. Freigabebuilds verwenden die dauerhaft fixierten, separaten TuxOS-Schlüssel. Die privaten Schlüssel bleiben im temporären Container. Hash und Version des Images sind im UKI verankert. Auf dem optischen Medium vergleicht der signierte Loader den Hash des Live-UKI mit dem eingebetteten Wert. Der Installer prüft das signierte Manifest gegen den im initramfs mitgelieferten öffentlichen Schlüssel. Ein Start ohne vertrauenswürdigen ersten Loader schützt nicht vor dem Austausch des gesamten Mediums.

Die CI-Schlüssel sind nicht Teil der werkseitigen Vertrauensdatenbank eines PCs. Die Secure-Boot-Tests mit OVMF qualifizieren den virtuellen Bootpfad, nicht jede reale Firmware. Für eigene eingeschriebene Schlüssel sind eine separat geschützte Signierumgebung, geprüfte Registrierung und Wiederherstellungswege erforderlich. Keine automatischen Firmwareänderungen. Ein schreibgeschütztes /usr schützt die verifizierten Inhalte. Manipulierbare Konfiguration, Dienste und Zustandsdaten ausserhalb dieses Baums bleiben ein Risiko bei physischem Zugriff.

Für eine explizite signierte Qualifikation und Freigabe können separate dauerhafte TuxOS-Schlüssel
über [ota/setup.sh](../ota/setup.sh) eingerichtet werden. Der Build vergleicht
die öffentlichen Fingerabdrücke mit der auf main hinterlegten Identität, bevor
er die Schlüssel verwendet. Das ersetzt weder die Hardwarefreigabe noch eine
vertrauenswürdige Secure-Boot-Einschreibung. Automatische CI-Builds verwenden
weiterhin kurzlebige Schlüssel.

### Experimenteller Shim-Bootpfad

Das Live-Medium und Neuinstallationen verwenden Debian Sids unveränderten Microsoft-signierten Shim und MokManager. Shim lädt auf dem Medium den TuxOS-signierten optischen Loader und auf der installierten ESP den signierten systemd-boot; die signierten UKIs, die Verity-Prüfung und A/B-Updates bleiben unverändert. Die TuxOS-Zertifikate sind nicht in der Debian-CA enthalten. Bei aktiviertem Secure Boot muss die Firmware dem Microsoft-UEFI-CA-Zertifikat des Debian-Shim vertrauen und der Benutzer das zum Release gehörende TuxOS-Zertifikat einmalig in MokManager (Enroll key from disk, EFI/BOOT/TuxOS.der) bestätigen. Vergleiche den SHA-256-Fingerabdruck mit der unabhängig bezogenen Release-Information, bevor du ihn bestätigst. Kein automatisches Eintragen, kein Abschalten von Shim-Validierung, keine Änderung der Firmware-Schlüssel. Die CI prüft sowohl die Ablehnung ohne registrierten TuxOS-Schlüssel als auch den erfolgreichen Start mit einem vorab registrierten MOK in einer isolierten virtuellen Variablendatei. Den manuellen Enrollment-Ablauf und echte Hardware müssen wir separat qualifizieren. Bestehende Installationen erhalten den neuen ESP-Bootloader nicht durch die bisherigen UKI-OTAs; eine getestete Migration ist notwendig.

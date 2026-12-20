# Sicherheitsmodell im Entwicklungszweig

Der Installer schreibt nur auf die für den VM-Test gekennzeichnete VirtIO-Platte unter QEMU. Kein physisches Gerät ist freigegeben. Prüfe bei jedem Test den Inhalt der VM-Konfiguration. Leite nie eine echte Festplatte durch. Der Helfer erhält eine begrenzte JSON-Anfrage über eine Pipe, prüft die Laufwerksgeneration und verwirft belegte Geräte. Der Live-Benutzer kann den Helfer über eine auf den Pfad beschränkte Polkit-Aktion starten. Die grafische Bestätigung allein ist keine Sicherheitsgrenze gegenüber anderen Prozessen desselben Live-Kontos. Vor einer Hardwarefreigabe braucht der privilegierte Teil eine unabhängige Bestätigung und eine erneute Prüfung gegen konkurrierende Zugriffe.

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

Die CI erzeugt kurzlebige, getrennte Schlüssel für EFI und das GPG-Manifest. Die privaten Schlüssel bleiben im temporären Container. Hash und Version des Images sind im UKI verankert. Auf dem optischen Medium vergleicht der signierte Loader den Hash des Live-UKI mit dem eingebetteten Wert. Der Installer prüft das signierte Manifest gegen den im initramfs mitgelieferten öffentlichen Schlüssel. Ein Start ohne vertrauenswürdigen ersten Loader schützt nicht vor dem Austausch des gesamten Mediums.

Die CI-Schlüssel sind nicht Teil der werkseitigen Vertrauensdatenbank eines PCs. Die Tests mit OVMF belegen keine Secure-Boot-Freigabe. Für eigene eingeschriebene Schlüssel sind eine separat geschützte Signierumgebung, geprüfte Registrierung und Wiederherstellungswege erforderlich. Keine automatischen Firmwareänderungen. Ein schreibgeschütztes /usr schützt die verifizierten Inhalte. Manipulierbare Konfiguration, Dienste und Zustandsdaten ausserhalb dieses Baums bleiben ein Risiko bei physischem Zugriff.

Für eine explizite VM-Qualifikation können separate dauerhafte TuxOS-Schlüssel
über [ota/setup.sh](../ota/setup.sh) eingerichtet werden. Der Build vergleicht
die öffentlichen Fingerabdrücke mit der auf main hinterlegten Identität, bevor
er die Schlüssel verwendet. Das ersetzt weder die Hardwarefreigabe noch eine
vertrauenswürdige Secure-Boot-Einschreibung. Automatische CI-Builds verwenden
weiterhin kurzlebige Schlüssel.

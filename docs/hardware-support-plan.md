# TuxOS – Vorbereitung des Hardware-Supports

**Status:** Planung und nicht-destruktive Vorbereitung. Physische Installation bleibt gesperrt.  
**Ziel:** Nachweisbar sichere Hardware-Erkennung und ein kontrollierter Freigabeprozess, bevor irgendein echter Datenträger beschrieben werden darf.

## Ausgangslage im aktuellen Stand

Der Installer ist absichtlich auf die CI-Testmaschine begrenzt:

- `installer/backend` akzeptiert beim Schreiben ausschliesslich `/dev/vda`, die Serienkennung `TUXOSTEST` und eine QEMU-DMI-Kennung.
- `docs/security.md` erklärt physische Installationen ausdrücklich als nicht freigegeben.
- `installer/model.py` erkennt derzeit nur ausgewählte Blockgerätepfade und Transporttypen.
- Das Backend prüft die Datenträgeridentität über Pfad, Major/Minor, `diskseq`, Seriennummer und Grösse. Es verwirft gemountete bzw. anderweitig belegte Geräte und führt vor dem Schreiben einen `systemd-repart`-Dry-Run aus.
- Die GUI-Einwilligung allein ist laut Sicherheitsdokumentation keine unabhängige Sicherheitsgrenze gegenüber anderen Prozessen derselben Live-Sitzung.

Diese Schutzmechanismen dürfen nicht entfernt oder durch eine einfache Geräteauswahl ersetzt werden.

## Zielbild für die erste Hardware-Qualifikationsstufe

Zunächst nur eine eng begrenzte x86-64-Klasse untersuchen:

- UEFI-Systeme mit 64-Bit-x86-Prozessor.
- SATA- und NVMe-SSDs als mögliche Installationsziele.
- GPT-Partitionierung.
- UEFI-Systempartition mit FAT.
- Secure Boot zunächst nur im dokumentierten Zustand: aktiv/inaktiv und mit klarer Warnung, solange TuxOS-Schlüssel nicht ausdrücklich eingeschrieben und getestet wurden.
- Kein Legacy-BIOS, kein ARM, kein RAID/VMD/Intel RST, kein Storage Spaces, kein Dual-Boot und keine externen USB-Installationsziele in der ersten Freigabestufe.

Das ist eine geplante Testmatrix, keine bereits zugesicherte Hardwarekompatibilität.

## Stufenplan

### Stufe 0 – Read-only Hardwareinventar

Implementiere einen Diagnosemodus, der keinerlei Datenträger verändert und keine privilegierten Schreiboperationen ausführt. Er soll strukturiert erfassen:

- Firmwaremodus (UEFI/Legacy), Secure-Boot-Status und Architektur.
- CPU-Modell und relevante CPU-Funktionen.
- PCI-Geräte und Treiberbindungen für Storage, Grafik, Netzwerk und Audio.
- Blockgeräte: Modell, Hersteller, Transport, Kapazität, Seriennummer soweit verfügbar, GPT/Partitionen, Dateisysteme, Mounts, Read-only-Status und Gerätebeziehungen.
- IOMMU/RAID/VMD-Hinweise und unbekannte Controller.
- Kernel-/Initramfs-Version und relevante Firmwarepakete.
- Fehlende Firmware sowie Geräte ohne gebundenen Treiber.

Datenschutz: Seriennummern und eindeutige Gerätekennungen standardmässig lokal halten oder in exportierten Berichten redigieren. Keine Netzübertragung und keine automatische Veröffentlichung.

### Stufe 1 – Kompatibilitätsprüfung ohne Schreibzugriff

- Unterstützte und unbekannte Hardware eindeutig unterscheiden.
- Bei unklarer Gerätezuordnung, RAID/VMD, Multipath, verschlüsselten oder gemounteten Datenträgern sowie unvollständiger Gerätehierarchie abbrechen.
- Installationsziel und alle Eltern-/Kindgeräte vollständig darstellen.
- Mehrere mögliche Ziele nicht automatisch auswählen.
- Vorhandene Betriebssysteme, EFI-Systempartitionen und andere Daten erkennen; in der ersten Hardware-Alpha keine Dual-Boot-Installation anbieten.
- Diagnosebericht und reproduzierbare Tests für virtuelle Geräte und gesammelte anonymisierte Inventare bereitstellen.

### Stufe 2 – Sicherheitsarchitektur für physische Schreibzugriffe

Vor Hardwarefreigabe zwingend:

1. Privilegierter Installer erhält eine eng begrenzte, typisierte Anfrage; keine beliebigen Kommandos oder Pfade.
2. Eine unabhängige, vertrauenswürdige Bestätigung ausserhalb der kontrollierbaren Live-Benutzersitzung muss das exakte physische Ziel mit Modell, Kapazität und Gerätekennung anzeigen.
3. Bestätigung muss an die zuvor geprüfte Geräteidentität gebunden sein; Änderungen an Pfad, Major/Minor, `diskseq`, Seriennummer, Grösse, Eltern-/Kindbeziehungen oder Mountstatus führen zum Abbruch.
4. Geräte müssen unmittelbar vor jedem destruktiven Schritt erneut geprüft und exklusiv gesperrt werden. Kein TOCTOU-Fenster zwischen Prüfung und Partitionierung/Formatierung.
5. Root-Helper muss das Ziel selbst aus vertrauenswürdigen Kernel-/sysfs-Daten auflösen. Kein Vertrauen in Gerätepfade oder Labels aus GUI-Eingaben.
6. Unbekannte Partitionstabellen, RAID-/VMD-/Multipath-Konstellationen, aktive Swap-/LVM-/LUKS-/MD-Geräte und alle belegten Geräte werden standardmässig abgelehnt.
7. Die Bestätigung muss die vollständige Datenlöschung, das konkrete Ziel und die fehlende Rückgängig-Funktion ausdrücklich nennen.
8. Sicherer Abbruch und Wiederanlauf bei Stromverlust, Fehlern und unvollständiger Partitionierung müssen getestet werden.
9. Keine automatische Firmwareänderung, Secure-Boot-Key-Enrollment oder Bootreihenfolgeänderung.

### Stufe 3 – Testlabor

Vor einer Freigabe sind reale Geräte erforderlich. Je Plattform mindestens:

- UEFI mit Secure Boot an und aus.
- NVMe und SATA, unterschiedliche Controller/Hersteller.
- Nur ein leerer dedizierter Testdatenträger; keine Nutzerdaten.
- Installationsmedium über USB, internes Zielmedium getrennt.
- Kaltstart, Neustart, Boot-Eintrag, EFI-Reparatur und Wiederherstellung.
- WLAN, Ethernet, Audio, Bluetooth, Grafikbeschleunigung, Suspend/Resume und Energiemanagement.
- Update, Rollback, Stromverlust während Download und während Installation.
- SMART-/NVMe-Status und Dateisystemintegrität nach mehreren Updatezyklen.

Jeder Test protokolliert Modell, Firmware, Kernel, Treiberversion, Testergebnis und bekannte Einschränkungen. Ergebnisse werden vor Veröffentlichung geprüft und freigegeben.

## Harte Sperren

- Die bestehende QEMU-only-Bedingung in `installer/backend` bleibt aktiv.
- Keine physischen Geräte an CI-Runner durchreichen.
- Keine echte Festplatte in QEMU-Passthrough-Tests verwenden.
- Keine Hardwarefreigabe aus einem erfolgreichen QEMU-Test ableiten.
- Keine Alpha-Release-Notiz darf eine Installation auf echter Hardware empfehlen.
- Die Sperre wird erst in einem separaten, reviewed Pull Request entfernt, nachdem Stufen 0–3 abgeschlossen und die Freigabe ausdrücklich beschlossen wurde.

## Erste umsetzbare Arbeitspakete

- [ ] Read-only Hardwareinventar als separates Werkzeug implementieren.
- [ ] Unit-Tests mit synthetischen sysfs-/lsblk-Daten für NVMe, SATA, USB, RAID/VMD, Multipath und mehrstufige Gerätebeziehungen.
- [ ] Berichtsschema mit Redaktion eindeutiger Seriennummern definieren.
- [ ] Kompatibilitätsmatrix und Testprotokoll-Vorlage hinzufügen.
- [ ] Threat Model und unabhängige Bestätigungsarchitektur reviewen.
- [ ] Dedizierte Testhardware und leere Testdatenträger festlegen.
- [ ] Installer-Schreibsperre erst nach Sicherheitsreview und Hardwareabnahme separat ändern.


## Architekturabgleich: Calamares

Calamares ist Referenz für die Geräte- und Partitionsverwaltung, nicht als vollständiger Hardware-Kompatibilitätsdetektor.

Beobachtete Upstream-Architektur:

- Das Partition-Modul nutzt **KPMcore**, dieselbe KDE-Bibliothek wie KDE Partition Manager, für Geräte-/Partitionsmodelle und Partitionsoperationen.
- Calamares ermittelt schreibbare Geräte über seine Gerätehilfen und baut daraus ein DeviceModel. Es verwendet ausserdem **os-prober** als Best-Effort-Erkennung vorhandener Betriebssysteme.
- Die Oberfläche und die Installationsjobs sind getrennte Module. Module kommunizieren über Global Storage; die Konfiguration bestimmt die Reihenfolge der Schritte.
- Calamares selbst stellt keine universelle Garantie bereit, dass WLAN, Grafik, Audio oder jedes Firmwarepaket auf beliebiger Hardware funktioniert. Das kommt primär aus Kernel, udev, Firmwarepaketen und der Live-Distribution.

Quellen:
- https://github.com/calamares/calamares/blob/calamares/src/modules/partition/README.md
- https://github.com/calamares/calamares/blob/calamares/src/modules/partition/core/PartitionCoreModule.cpp
- https://github.com/calamares/calamares/blob/calamares/src/modules/README.md
- https://calamares.io/about/

### Konsequenz für TuxOS

1. **KPMcore evaluieren und bevorzugen**, statt eine eigene vollständige Blockgeräte-/Partitionsmodellierung zu schreiben. Zuerst nur zur read-only Inventarisierung und Anzeige einsetzen. Verfügbarkeit, Qt-/KDE-Version und Debian-Sid-ABI prüfen, bevor eine Abhängigkeit aufgenommen wird.
2. **systemd-repart bleibt vorerst der Schreibpfad.** TuxOS hat ein eigenes A/B-artiges, verity-geschütztes Layout mit separatem verschlüsseltem Home. Calamares/KPMcore-Partitionsoperationen dürfen dieses Layout nicht unkontrolliert verändern. KPMcore liefert zunächst die Geräte- und Partitionssicht; systemd-repart erstellt später das exakt definierte TuxOS-Layout.
3. **Hardwarekompatibilität nicht mit Datenträgererkennung verwechseln.** Die Live-Umgebung muss mit dem Debian-Sid-Kernel, passender Firmware und Treibern möglichst viele Geräte bereits vor dem Installer erkennen. Der Diagnosebericht ergänzt das um verständliche Status- und Warnhinweise.
4. **os-prober nicht blind übernehmen.** Eine vorhandene OS-Erkennung ist nützlich für Diagnose und spätere Dual-Boot-Planung, aber die erste TuxOS-Hardwarefreigabe bleibt auf leere dedizierte Datenträger beschränkt.
5. **Modulare Grenzen übernehmen.** Hardwareinventar, Kompatibilitätsbewertung, Partitionsplanung und privilegierte Installation sollen getrennte Komponenten mit klaren Datenverträgen bleiben. Das passt zur bestehenden Kirigami-Oberfläche und zum eng begrenzten Backend.

Calamares ist damit ein Architekturvorbild für Geräte- und Partitionsmodelle. Es ist kein Grund, den TuxOS-Installer durch Calamares zu ersetzen oder die bestehende QEMU-Schreibsperre zu lockern.


## Nutzerziel: echte Hardwareinstallation zum Testen

Die Hardware-Unterstützung soll ausdrücklich nicht bei einem read-only Diagnosewerkzeug enden. Ziel ist eine tatsächlich ausführbare Installation auf einem dedizierten Test-PC mit leerer, entbehrlicher SSD. Das read-only Inventar ist nur die erste Vorstufe, um das richtige Ziel sicher zu identifizieren.

### Geplanter Hardware-Testmodus

- Eigenständiger, ausdrücklich aktivierter Modus `TUXOS_HARDWARE_TEST=1`; niemals automatisch aus einer erkannten physischen Maschine ableiten.
- Zielplattform in der ersten Runde: x86-64 UEFI, zunächst NVMe und SATA.
- Datenträgerauswahl wie bei Calamares mit Modell, Hersteller, Transport, Kapazität, Serienkennung (UI lokal; exportierte Logs redigiert), vorhandenen Partitionen und Mountstatus.
- Installation zunächst nur auf einen vollständig leeren, dedizierten Testdatenträger. Vorhandene Partitionen/OS-Installationen, Dual-Boot, RAID/VMD/RST, Multipath, USB-Zieldatenträger und mehrdeutige Gerätebeziehungen führen zum Abbruch.
- Vor dem Schreiben: ausführliche Zusammenfassung des exakten Zieldatenträgers, vollständige Löschwarnung und bewusste Bestätigung durch Eingabe einer aus dem Gerätedatensatz abgeleiteten Bestätigungsphrase.
- Privilegierter Helfer löst das Ziel selbst auf und bindet die Zustimmung an die vollständige Geräteidentität. Identität, Eltern-/Kindstruktur, Mounts und belegte Geräte werden unmittelbar vor Partitionierung und vor jedem Formatierungsschritt erneut geprüft.
- Exklusive Geräte-/Block-Device-Sperren und erneute Prüfung minimieren Race-/TOCTOU-Risiken. Wenn die Plattform keine verlässliche exklusive Sperre zulässt, Abbruch.
- Das TuxOS-Layout wird weiterhin exakt durch systemd-repart und den bestehenden verifizierten Image-/verity-Installationspfad erzeugt. KPMcore dient zunächst Geräte-/Partitionsmodell und UI; keine konkurrierenden Schreibpfade.
- Keine automatische Änderung von Firmwareeinstellungen, Secure-Boot-Keys oder Bootreihenfolge. Boot-Einträge nur über den dokumentierten UEFI-Pfad, mit sicherem Fehler-/Recovery-Verhalten.
- Der QEMU-Testmodus bleibt separat und unverändert. Hardwaremodus darf nicht durch CI-Runner aktiviert oder getestet werden.

### Freigabe- und Testvoraussetzungen

Vor dem ersten realen Schreibtest müssen die unabhängige Bestätigung ausserhalb des normalen Installer-UI-Prozesses, Gerätebindung, exklusive Sperre, Stromausfall-/Abbruchbehandlung und Wiederherstellung geprüft sein. Danach erfolgt der erste Test ausschliesslich auf einem dedizierten PC und einer leeren Ersatz-SSD ohne Nutzerdaten. Erst nach erfolgreicher Installation, Boot, Netzwerk/Grafik/Audio/Suspend und Update/Rollback darf das Gerät in die Hardware-Kompatibilitätsliste aufgenommen werden.

**Wichtig:** Der aktuelle Code bleibt weiterhin QEMU-only. Diese Ergänzung ändert keine Schreibberechtigungen. Sie definiert das gewünschte, tatsächlich schreibende Hardware-Testziel und die Sicherheitsbedingungen für dessen Implementierung.


## Testplattformen: VirtualBox und echter PC

Die Qualifikation wird in zwei getrennten Testspuren durchgeführt. Beide sind ausdrücklich gewünscht; VirtualBox ersetzt den Test auf physischer Hardware nicht.

### A. VirtualBox – reproduzierbare Installations- und Regressionstests

- Aktuelle stabile VirtualBox-Version auf einem unterstützten Host.
- Neue VM mit UEFI/EFI aktiviert und Secure Boot zunächst deaktiviert.
- Virtuelle Systemplatte als leere VDI, zunächst 64 GiB oder grösser.
- SATA als Baseline; NVMe-Controller zusätzlich separat testen, sofern von der eingesetzten VirtualBox-Version unterstützt.
- Installations-ISO als virtuelles optisches Laufwerk; Netzwerk zunächst NAT, danach Bridged optional.
- Snapshots vor Installation, nach Erststart und vor Updates.
- Vollständigen Installationsablauf einschliesslich Partitionierung und Formatierung auf der virtuellen Platte ausführen.
- Kaltstart, Neustart, Bootloader/EFI, Plasma, Auflösung, Maus/Tastatur, Netzwerk, Audio, Tuxupdate, Update und Rollback prüfen.
- Fehlerfälle: zu kleine Platte, fehlender Speicherplatz, Installationsabbruch, beschädigtes/fehlendes Update-Artefakt und Rollback.
- Keine physische Platte per Raw-Disk-/Passthrough in die VM einbinden.

### B. Echter PC – Hardware- und Treiberqualifikation

- Dedizierter Test-PC und separate, entbehrliche SSD; keine produktiven Datenträger anschliessen.
- Zunächst nur UEFI x86-64, NVMe oder SATA, Secure Boot dokumentiert und zunächst deaktiviert.
- Installation auf der leeren Test-SSD, sobald die Hardware-Schreibfreigabe nach dem Sicherheitsreview implementiert ist.
- Grafikbeschleunigung, WLAN/Ethernet, Bluetooth, Audio, Suspend/Resume, Helligkeits-/Tastensteuerung, Neustart und Kaltstart prüfen.
- Mehrere Update-/Rollback-Zyklen und Wiederherstellungsverhalten testen.

### Ergebnisführung

VirtualBox-Ergebnisse und physische Hardware-Ergebnisse werden getrennt protokolliert. Ein erfolgreicher VirtualBox-Test gilt nur als VM-Kompatibilität; eine Hardwarefreigabe erfordert erfolgreiche Tests auf dem jeweiligen realen Gerät.


## Vereinfachte Produktentscheidung: ein Installer für alle Umgebungen

Die zuvor beschriebenen getrennten Hardware- und VM-Modi sind **nicht** das gewünschte Produktverhalten. TuxOS soll einen einzigen Installer und denselben Installationsablauf für QEMU, VirtualBox und physische PCs verwenden.

### Gewünschtes Verhalten

- Beim Start erkennt der Installer alle geeigneten Datenträger automatisch über die normalen Linux-Geräteschnittstellen.
- Er zeigt sie in einer gemeinsamen Auswahl mit Modell/Name, Schnittstelle und Grösse an.
- Der Nutzer wählt das Installationsziel selbst; es gibt keine automatische Vorauswahl eines destruktiven Ziels.
- Nach Auswahl erscheint genau eine kurze, klare Bestätigung, zum Beispiel:  
  **„Alle Daten auf ‘Samsung SSD, 500 GB’ werden gelöscht. Möchtest du TuxOS auf diesem Laufwerk installieren?“**
- Aktionen: **Abbrechen** und **Laufwerk löschen und installieren**.
- Nach Bestätigung wird ohne weitere künstliche Moduswahl oder zusätzliche Freigabestufen installiert.
- Derselbe UI-Ablauf gilt für virtuelle Laufwerke in QEMU/VirtualBox und echte SSDs im PC.

### Technische Sicherheitsregeln bleiben unsichtbar im Hintergrund

Die Vereinfachung betrifft die Nutzerführung, nicht die Korrektheit des Schreibpfads:

- Das Backend prüft vor dem Schreiben erneut, dass das ausgewählte Gerät noch dasselbe ist und dass keine System-/Live-Medien oder anderweitig belegten Datenträger betroffen sind.
- Wenn sich das Gerät seit der Auswahl geändert hat, es gemountet/belegt ist oder nicht eindeutig identifiziert werden kann, bricht die Installation mit einer verständlichen Meldung ab.
- Keine beliebigen Gerätepfade oder Kommandos aus der Oberfläche direkt als Root ausführen.
- Das bestehende TuxOS-Partitionslayout wird weiterhin reproduzierbar über den vorgesehenen systemd-repart-/Installationspfad erstellt.
- QEMU und VirtualBox verwenden denselben Installer und dürfen ihre eigens angelegten virtuellen Testplatten vollständig partitionieren und formatieren.
- Physische Geräte werden ebenfalls unterstützt; es gibt keinen künstlichen QEMU-only-Modus als Produktfunktion. CI bleibt trotzdem auf virtuelle Testdatenträger begrenzt und erhält keinen Zugriff auf echte Hostplatten.
- Keine separaten Hardware-Testschalter, keine zusätzliche Bestätigungsphrase, kein verpflichtender separater Freigabeprozess und keine Dual-Boot-/RAID-Sonderunterstützung als Voraussetzung für die erste einfache Installation. Nicht unterstützte oder mehrdeutige Konfigurationen werden mit einer verständlichen Fehlermeldung abgelehnt.

Diese Produktentscheidung ersetzt die vorherigen Vorschläge zu separaten `TUXOS_HARDWARE_TEST`- und VM-Modi. Sie hebt nicht die technische Pflicht auf, das ausgewählte Ziel korrekt zu identifizieren und das Live-System vor versehentlichem Überschreiben zu schützen.

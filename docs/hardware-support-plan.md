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

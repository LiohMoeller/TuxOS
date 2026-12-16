# TuxOS

**Dein Computer. Mit Linux.**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · [Português](README.pt-BR.md) · [日本語](README.ja.md)

TuxOS ist ein modernes Linux-Betriebssystem für PCs und Notebooks (AMD64). Es verbindet die Aktualität von Debian Sid mit KDE Plasma 6 und Wayland. Das schreibgeschützte Basissystem wird mit dm-verity auf Integrität geprüft. Anwendungen installierst du über Discover als Flatpak, Systemupdates übernimmt Tuxupdate. TuxOS ist das Desktop-Pendant zu Tuxphone: Beide Projekte teilen technische Grundlagen. Ein Smartphone, ein Onlinekonto oder ein Cloud-Dienst sind nicht erforderlich.

> **Entwicklungsstand:** Technische Alpha: Live-Start, Installation, Neustart, Anmeldung, Discover, Update und Rückkehr zum vorigen Systemstand wurden in QEMU erfolgreich geprüft. Es gibt noch keine freigegebene ISO. Der Installer akzeptiert nur die dedizierte QEMU-Testplatte; der produktive Updatekanal und echte Hardware sind noch nicht freigegeben. Verwende die Images nicht auf einem Arbeitsrechner. [Testergebnisse](https://github.com/LiohMoeller/TuxOS/actions/runs/49836977307) · [Quellcode](https://github.com/LiohMoeller/TuxOS)

[Projektwebsite](https://liohmoeller.github.io/TuxOS/de/) · [Testergebnisse / QEMU](docs/validation.md)

## Echte Aufnahmen aus QEMU

![Früherer Installer · Willkommensseite](docs/screenshots/TuxOS-20261216134600-de.png)

*Die Aufnahmen zeigen einen früheren Entwicklungsstand, noch nicht das neue Installer-Design.*

[Früherer Installer · Installation abgeschlossen](docs/screenshots/TuxOS-20261216140152-installed.png) · [Plasma-Anmeldung nach Start von der virtuellen SSD](docs/screenshots/TuxOS-20261216144024-greeter.png)

## Ausprobieren und installieren

Die Referenzumgebung ist ein AMD64-Rechner mit UEFI, virtueller Grafikkarte, 6 GiB RAM, zwei CPU-Kernen und einer leeren 64-GiB-SSD. Das sind die Testparameter. Die tatsächliche Mindestkapazität der SSD hängt von der Grösse des Images ab.

1. Prüfe vor dem Start die Signatur und die SHA256-Prüfsummen wie in der [Bauanleitung](docs/build.md) beschrieben. Ein mitgeliefertes Testzertifikat allein belegt keine Herkunft.
2. Nutze für den VM-Test die ISO als optisches UEFI-Laufwerk. Für spätere freigegebene Hybrid-ISOs kannst du den KDE ISO Image Writer verwenden. Vergleiche Modell und Kapazität des USB-Sticks vor dem Schreiben. Sein gesamter Inhalt wird gelöscht. Kopiere die ISO nicht als gewöhnliche Datei.
3. Wähle im Bootmenü «TuxOS ausprobieren oder installieren». Die Live-Sitzung soll automatisch starten. Änderungen im temporären Overlay gehen beim Ausschalten verloren.
4. Öffne «TuxOS installieren» auf dem Desktop oder im Anwendungsmenü. Prüfe Sprache, Tastatur im Testfeld, Region und Zeitzone. Schweizer Deutsch und Französisch haben eigene Tastaturlayouts. Für die Schweiz stehen de_CH, fr_CH und it_CH zur Verfügung.
5. Wähle das Ziellaufwerk bewusst aus. Eine Installation neben einem vorhandenen System wird noch nicht unterstützt. Notiere vorab, welches Gerät leer sein darf.
6. Vergib Benutzername, Rechnername und ein langes, einzigartiges Passwort. Prüfe die Zusammenfassung. Erst deine Bestätigung und der Klick auf «TuxOS installieren» starten den Schreibvorgang. Das gesamte ausgewählte Laufwerk wird neu partitioniert.
7. Entferne nach erfolgreicher Installation das Medium beim Neustart. Bei einer Fehlermeldung den Rechner nicht als erfolgreich installiert behandeln.

## Alltag

Die Paketauswahl umfasst Dolphin, Konsole, Kate, Ark, Spectacle, Gwenview, Okular, KCalc, Systemmonitor, KDE Connect und Discover. Firefox aus Sid ist für den Offlinebetrieb Teil des Systemimages. Eine zweite Browserinstallation ist nicht vorgesehen. Plasma bleibt über die Systemeinstellungen anpassbar.

Flathub wird pro Benutzer mit einem lokal gespeicherten, auf seine Prüfsumme geprüften Eintrag initialisiert. Nach erfolgreicher Einrichtung verhindert eine Markierung das erneute Hinzufügen einer bewusst entfernten Quelle. Prüfe bei Problemen mit Discover zuerst die Benutzerquelle mit `flatpak remotes --user`. Für den Download zusätzlicher Anwendungen ist Internet nötig. Die Systemaktualisierung gehört zu Tuxupdate. Führe keine Paketupgrades mit apt auf der Installation durch.

## Anmeldung und Wiederherstellung

Der erste Benutzer gehört zur Gruppe sudo. systemd-homed verwaltet pro Konto ein eigenes LUKS2-Image auf der Home-Partition. Das Anmeldepasswort soll dieses Image öffnen. Für ein weiteres Konto ist `sudo homectl create NAME --storage=luks --fs-type=ext4` vorgesehen. Verwende `homectl passwd` für Passwortänderungen. Die Plasma-Kontoverwaltung ist noch nicht für diesen Ablauf qualifiziert.

Eine Bildschirmsperre lässt die Daten einer laufenden Sitzung in der Regel zugänglich. Melde dich vollständig ab und prüfe den Zustand mit `homectl inspect NAME`. Sichere wichtige Daten separat und verschlüsselt. Ohne Passwort, vorher eingerichteten Wiederherstellungsschlüssel oder Sicherung kann ein verlorener Zugang endgültig sein. Die aktuelle Version legt keinen automatischen Ersatzschlüssel an.

## Systemwechsel

Das Image für /usr und der zugehörige Verity-Baum haben jeweils zwei GPT-Plätze. Die signierte Kerneldatei enthält Versionsnummer und Root-Hash. Ein unvollständiger Download kann als Teilinstallation zurückbleiben. Der [Transfertest](tools/transfer-test) prüft die Bereinigung mit systemd-sysupdate und den erneuten Abruf. Der produktive Kanal ist geschlossen.

Für einen Rückweg ist die Auswahl des vorigen Kernel-Eintrags im systemd-boot-Menü vorgesehen. Der vorherige Stand muss noch vorhanden sein. Die persönlichen Dateien und die persistenten Einstellungen werden dabei nicht auf einen älteren Stand zurückgesetzt. Die vollständige Rückkehr und die automatische Bootbewertung sind erst nach den VM-Tests freigegeben.

## Hardware und Sicherheit

[Testergebnisse und Aufnahmen aus QEMU](docs/validation.md)

Intel und AMD, Mesa, freie NVIDIA-Treiber, WLAN- und Bluetooth-Firmware, PipeWire, CUPS, Scanner und fwupd sind in der Paketauswahl berücksichtigt. Tests auf echten Geräten stehen aus. Prüfe besonders Suspend, Akkulaufzeit, externe Bildschirme, Audio, WLAN, Touchpad und Firmware. Proprietäre NVIDIA-Kernelmodule sind nicht integriert. Eine spätere Integration braucht pro Kernel gebaute, geprüfte und signierte Module.

Lies das [Sicherheitsmodell](docs/security.md) zu unverschlüsselten Systemdaten, Schlüsseln und Secure Boot sowie die [Architekturentscheidungen](docs/architecture.md). Die [Bauanleitung](docs/build.md) beschreibt Tests, CI und Prüfsummen.

## Lizenz

Eigener TuxOS-Code steht unter [GPL-3.0-or-later](LICENSE). Die Lizenzangaben der mitgelieferten Pakete und übernommenen Komponenten bleiben gültig. Das Weltraumbild stammt aus VibeOS über Tuxphone mit Aufnahmen der NASA. Tux wurde von Larry Ewing mit GIMP erstellt. Einzelheiten und weitere Urheber stehen in den [Bildnachweisen](branding/CREDITS).

## Weitere Projekte

[Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate) · [Mitmachen](https://github.com/LiohMoeller/TuxOS/issues)

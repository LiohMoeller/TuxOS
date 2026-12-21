# Architekturentscheidungen

## Herkunft

| Quelle | Beobachtung und Entscheidung |
| --- | --- |
| [Tuxphone](https://github.com/LiohMoeller/Tuxphone/tree/515d9aeb963b5c2b546b0682fa17d46fc8305579) | Debian Sid, mkosi, versioniertes /usr, Verity, persistente Daten, homed mit yescrypt und home1, benutzerspezifisches Flathub, Zeitstempel in UTC. Der Desktop verwendet weder das ARM-Hardwarearchiv noch den mobilen Greeter. |
| [BengalOS](https://github.com/LiohMoeller/bengalos-recipes/tree/98c9f9480a964c3e04e8d311a8a1222966c9ad61) | Das Profil image-immutable trennt die Transfers für /usr und UKI. TuxOS übernimmt den Versionsschutz mit %A, die Zählung der Bootversuche und die Reihenfolge der Aktivierung. |
| [KDE Linux](https://invent.kde.org/kde-linux/kde-linux) | mkosi erzeugt einen Verzeichnisbaum. build.sh verarbeitet diesen weiter zu EROFS und verteilt Live-Inhalte getrennt. TuxOS verwendet einen Sid-Baum und Debian live-boot mit SquashFS und Zstd. |
| [Tuxphone-Installer](https://github.com/LiohMoeller/Tuxphone-Installer/tree/958d44eea0029ee3e5a95129bdba29a6e6c63d57) | Übernommen sind die Sprachauswahl und das Tux-Motiv. Die Oberfläche orientiert sich am Kirigami-Welcome von Tuxphone. Die Electron- und Fastboot-Logik wird für einen UEFI-PC nicht benötigt. |
| [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate) | Gemeinsame Qt6-Anwendung mit systemd-D-Bus, Benachrichtigungen und zeitlich beschränktem Inhibitor. Das gepinnte Paket 0.1.0~alpha4 enthält noch nicht die Netzwerkänderungen aus PR 1. |

## Ein Datenbestand für Live, Installation und Update

Das Live-Medium legt eine flüchtige Overlay-Schicht über das geprüfte SquashFS. Das Image enthält ausser /usr auch den initialen Zustand für die kleine beschreibbare Wurzel. Der Installer kopiert diese Daten vom unteren, schreibgeschützten Mount. Der Live-Benutzer und die automatische Anmeldung entstehen erst im Overlay. Die Installation übernimmt weder dessen Konto noch geänderte Netzwerkeinstellungen.

Der versionierte Type-1-Eintrag in /loader/entries auf der ESP liefert Versionsnummer und Root-Hash. Das initramfs richtet dm-verity ein, montiert das SquashFS und bindet dessen /usr in die persistente Wurzel ein. Die Bootparameter sind ausserhalb der Kernelsignatur. Siehe [Sicherheitsgrenzen](security.md). Die unveränderten Startdaten ausserhalb von /usr werden mit jedem Image transportiert, aber nach der Installation nicht erneut über die persönlichen Einstellungen geschrieben. Eine spätere Migration von /etc und /var erfordert separat getestete, rückwärtskompatible Schritte. Das gilt auch für Systemkonten und die dpkg-Datenbank.

| GPT-Bereich | Allokation |
| --- | --- |
| ESP | 1536 MiB für Shim, systemd-boot, zwei Kernel mit Initramfs und zwei Starteinträge |
| /usr A und B | Je mindestens 4096 MiB, sonst aufgerundete Imagegrösse plus 40 Prozent |
| Verity A und B | Je mindestens 128 MiB, sonst aufgerundete Baumgrösse plus 40 Prozent |
| Wurzel | ext4, 8 bis 32 GiB |
| Home | ext4, mindestens 8 GiB, Gewicht 9000 für den restlichen Platz |

Die zweite Partition jedes Paars ist anfangs frei. Erst nach dem ersten erfolgreichen Update existieren zwei bootfähige Stände. Standard-SquashFS, ext4 und LUKS2 vereinfachen die Diagnose und vermeiden die doppelte Copy-on-Write-Schicht einer grossen Home-Image-Datei auf Btrfs. Btrfs könnte Snapshots ermöglichen, würde aber eine abgestimmte Platzverwaltung für die innere und äussere Schicht benötigen. Die erste Home-Datei erhält 70 Prozent des freien Home-Speichers. Weitere Konten brauchen Kapazitätsplanung.

## Updategrenzen

Tuxupdate nutzt die D-Bus-Methoden CheckNew, Acquire und Install. Debian aktiviert in der geprüften Version 263~rc3-1 das CLI systemd-sysupdate. Der zusätzliche Build aktiviert sysupdated im gleichversionierten Debian-Quellpaket und prüft die Auflösung der Bibliotheken. Sobald Debian selbst beide Schnittstellen liefert, überspringt das Skript den Zusatzbuild.

Acquire kann bereits in den inaktiven Slot schreiben und braucht dafür Platz. Install aktiviert die vorbereiteten Ressourcen. Erst ein Neustart wechselt das laufende System. Ein beschädigtes Objekt kann einen partiellen Zustand erzeugen. Der Dateitest bereinigt ihn mit vacuum und prüft die Integrität der geschützten Version vor dem erneuten Abruf. Der Provider liest den separaten Feed ota-amd64-bls-v1. Nur die QA-VM verwendet einen lokalen Testeingang.

Die zusammengehörenden Transfers verwenden dieselbe Version. Die Reihenfolge ist /usr, Verity-Baum, Kernel, Initramfs und zuletzt der Starteintrag. Die laufende Version bleibt durch ProtectVersion=%A erhalten. Der erste Stand hat keinen Zähler. Für Updates beginnt der Zähler bei drei Versuchen. systemd-bless-boot bestätigt einen erfolgreichen Start. Nach drei unbestätigten Versuchen wählt systemd-boot beim nächsten Start den älteren funktionsfähigen Eintrag. Das setzt einen Neustart voraus. Bei einem Hänger ohne Watchdog kann ein manueller Neustart erforderlich sein. Über das Bootmenü lässt sich der Vorgänger einmalig wählen.
 Es existiert keine Verbindung zu Tuxphone-Feeds.

Ein zurückgezogenes Manifest bleibt zurückgezogen. Bei einer späteren Veröffentlichung müssen Freigaben an die exakte Artefakt-Prüfsumme gebunden sein. Das Entfernen einer Freigabe muss auch das Veröffentlichen aus einem alten CI-Lauf sperren. Bereits erworbene Updates lassen sich durch Löschen eines Manifests allein nicht zuverlässig zurückrufen.

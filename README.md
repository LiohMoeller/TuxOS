# TuxOS

**Dein Computer. Mit Linux.**

Deutsch · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md)

TuxOS kombiniert **KDE Plasma** mit einem unveränderlichen Debian Sid. Der Desktop läuft unter Wayland und lässt sich wie gewohnt anpassen. Zusätzliche Apps installierst du über Discover als Flatpaks in deinem Benutzerkonto. Dein persönliches Verzeichnis ist mit LUKS2 verschlüsselt.

TuxOS ist das Desktop-Pendant zu Tuxphone. Beide Projekte teilen technische Grundlagen und das Updateprogramm Tuxupdate. Du brauchst kein Smartphone, kein Onlinekonto und keinen Cloud-Dienst.

## Computer und Images

| Plattform | Stand |
| --- | --- |
| Intel- und AMD-PCs (64 Bit, UEFI) | In Entwicklung |
| QEMU (AMD64, UEFI) | In der VM getestet |

> [!WARNING]
> TuxOS befindet sich in einer frühen Entwicklungsphase. Es gibt noch keine freigegebene ISO. Der Installer akzeptiert derzeit nur die eigens dafür eingerichtete virtuelle Testplatte. **Bei der Installation wird das gesamte Ziellaufwerk gelöscht.** Verwende noch keinen Arbeitsrechner.

[Builds und Testresultate](https://github.com/LiohMoeller/TuxOS/actions) · [QEMU-Aufnahmen aus Build 32](https://github.com/LiohMoeller/TuxOS/actions/runs/50163060542)

**Test-ISO für QEMU (AMD64):** [Aktuelle CI-Builds](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) · [Geprüfter Build 35](https://github.com/LiohMoeller/TuxOS/actions/runs/50261124669). Wähle einen erfolgreichen, höchstens zwei Tage alten Lauf und lade unter „Artifacts“ das Archiv `unqualified-ci-media` herunter (GitHub-Anmeldung erforderlich). Es enthält die ISO und die Prüfdateien. Die Artefakte verfallen nach zwei Tagen. Nur für isolierte QEMU-Test-VMs; keine freigegebene ISO.

## TuxOS in QEMU ausprobieren

Du kannst den Desktop und den grafischen Installer in einer virtuellen Maschine ausprobieren. Für unsere Tests verwenden wir einen virtuellen AMD64-Rechner mit UEFI, zwei CPU-Kernen, 6 GiB RAM und einer leeren virtuellen SSD mit 64 GiB. Die tatsächliche Mindestgrösse hängt vom Image ab.

Die [Bauanleitung](docs/build.md) erklärt, wie du ein Testimage erstellst und Signaturen sowie SHA-256-Prüfsummen überprüfst. Ein mitgeliefertes Testzertifikat allein belegt keine Herkunft.

Starte die virtuelle Maschine mit der ISO als optischem Laufwerk. Wähle **TuxOS ausprobieren oder installieren**. Änderungen am Live-System gehen beim Ausschalten verloren.

## TuxOS mit dem grafischen Installer installieren

Öffne **TuxOS installieren** auf dem Live-Desktop.

### 1. Sprache wählen

Wähle deine Sprache. Der Assistent stellt dir TuxOS vor und führt dich durch die Installation.

![Willkommensseite des TuxOS-Installers (Build 32)](docs/screenshots/TuxOS-20261217213544-de.webp)

### 2. Tastatur und Region einrichten

Wähle deine Tastaturbelegung und teste Sonderzeichen im Eingabefeld. Stelle danach Region und Zeitzone ein. Für die Schweiz stehen deutsche und französische Tastaturbelegungen sowie die entsprechenden Regionen bereit.

### 3. Laufwerk und Benutzerkonto wählen

Wähle die leere virtuelle SSD. Erstelle dein Benutzerkonto, gib dem Computer einen Namen und vergib ein langes, einzigartiges Passwort. Das Passwort entsperrt auch dein verschlüsseltes Home-Verzeichnis.

### 4. Installation bestätigen

Prüfe die Zusammenfassung und kontrolliere besonders das Ziellaufwerk. Erst deine ausdrückliche Zustimmung startet die Installation. Lass den Computer eingeschaltet. Entferne nach erfolgreicher Installation die ISO beim Neustart.

## Erster Start

Melde dich mit dem gerade erstellten Konto am Plasma Login Manager an. Danach öffnet sich KDE Plasma.

![Plasma Login Manager (Build 32)](docs/screenshots/TuxOS-20261217213544-greeter.webp)

Bewahre dein Passwort sicher auf. Ohne Passwort oder einen zuvor eingerichteten Wiederherstellungsweg kannst du den Zugriff auf deine Daten verlieren. Sichere wichtige Dateien separat und verschlüsselt.

## Apps installieren

TuxOS bringt unter anderem Firefox, Dolphin, Konsole, Kate, Ark, Spectacle, Gwenview und Okular mit. In **Discover** kannst du weitere Apps von Flathub installieren und aktualisieren. Flathub wird für dein Benutzerkonto eingerichtet. Wenn die Liste leer ist, prüfe deine Internetverbindung und öffne Discover erneut. Mit `flatpak remotes --user` kannst du deine persönlichen Quellen anzeigen.

![Discover auf dem installierten Plasma-Desktop (Build 27)](docs/screenshots/TuxOS-20261217202918-desktop.webp)

## Wie bekomme ich Updates?

Systemupdates installierst du über **Tuxupdate**, App-Updates über Discover. TuxOS aktualisiert das unveränderliche Basissystem als Ganzes, statt einzelne Systempakete mit apt zu aktualisieren. Die beiden System-Slots erlauben die Rückkehr zur vorherigen vorhandenen Version; persönliche Dateien und Einstellungen werden dabei nicht zurückgesetzt.

![Tuxupdate alpha8 – Systemupdate (Build 32)](docs/screenshots/TuxOS-20261217213544-tuxupdate.webp)

Der [Build-Workflow](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) erstellt Images bei relevanten Änderungen, manuell und jeden Montag. Der öffentliche Updatekanal ist noch nicht freigegeben.

## Hilfe und Lizenzen

Bei Problemen kannst du [einen Fehler melden](https://github.com/LiohMoeller/TuxOS/issues). Gib die Image-Version und Fehlermeldung an und entferne persönliche Daten aus Protokollen.

Weitere Informationen: [Architektur](docs/architecture.md) · [Sicherheit](docs/security.md) · [Testnachweise](docs/validation.md)

Der eigene Code steht unter [GPL-3.0-or-later](LICENSE). Die [Bildnachweise](branding/CREDITS) nennen die Herkunft und Lizenzen des Weltraum-Artworks und der Icons.

Weitere Projekte: [Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate)

# TuxOS

**Dein Computer. Mit Linux.**

Deutsch · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md)

Mit TuxOS möchten wir dir die Freiheit von Linux auf deinen Computer bringen. Dazu verbinden wir **KDE Plasma** mit einer unveränderlichen Basis aus Debian Sid. Dein Desktop läuft unter Wayland und lässt sich ganz nach deinen Wünschen gestalten. Über Discover kannst du zusätzliche Apps als Flatpaks in deinem eigenen Benutzerkonto installieren, während dein persönliches Verzeichnis durch LUKS2 geschützt ist.

Vielleicht kennst du bereits Tuxphone, unser Linux-System für Smartphones. TuxOS ist das Gegenstück für deinen Computer und teilt mit Tuxphone sowohl die technische Grundlage als auch das Updateprogramm Tuxupdate. Dabei bleibt dein Computer ganz für sich nutzbar: Du brauchst weder ein Smartphone noch ein Onlinekonto oder einen Cloud-Dienst.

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

Wenn du TuxOS installieren möchtest, öffne auf dem Live-Desktop die Anwendung **TuxOS installieren**. Der grafische Assistent begleitet dich Schritt für Schritt durch die Einrichtung.

### 1. Sprache wählen

Nachdem du deine Sprache ausgewählt hast, stellt dir der Assistent TuxOS vor und begleitet dich durch die weiteren Schritte.

![Willkommensseite des TuxOS-Installers (Build 32)](docs/screenshots/TuxOS-20261217213544-de.webp)

### 2. Tastatur und Region einrichten

Wähle zunächst deine Tastaturbelegung. Im Eingabefeld kannst du ausprobieren, ob auch Sonderzeichen wie erwartet funktionieren. Anschliessend stellst du deine Region und Zeitzone ein. Für die Schweiz stehen deutsche und französische Tastaturbelegungen sowie die entsprechenden Regionen bereit.

### 3. Laufwerk und Benutzerkonto wählen

Für die Installation wählst du die leere virtuelle SSD aus. Anschliessend erstellst du dein Benutzerkonto, gibst deinem Computer einen Namen und legst ein langes, einzigartiges Passwort fest. Mit diesem Passwort entsperrst du später auch dein verschlüsseltes Home-Verzeichnis.

### 4. Installation bestätigen

Nimm dir einen Moment Zeit, um die Zusammenfassung zu prüfen, und achte besonders darauf, dass du das richtige Ziellaufwerk ausgewählt hast. Erst wenn du ausdrücklich zustimmst, beginnt die Installation. Lass deinen Computer währenddessen eingeschaltet und entferne die ISO beim Neustart, sobald die Installation erfolgreich abgeschlossen ist.

## Erster Start

Nach dem Neustart kannst du dich mit deinem neuen Benutzerkonto am Plasma Login Manager anmelden. Anschliessend begrüsst dich dein KDE-Plasma-Desktop.

![Plasma Login Manager (Build 32)](docs/screenshots/TuxOS-20261217213544-greeter.webp)

Bitte bewahre dein Passwort gut auf: Ohne dieses oder einen zuvor eingerichteten Wiederherstellungsweg kannst du den Zugriff auf deine Dateien verlieren. Wir empfehlen dir deshalb, wichtige Dateien zusätzlich separat und verschlüsselt zu sichern.

## Apps installieren

Mit TuxOS erhältst du bereits eine Auswahl an Anwendungen wie Firefox, Dolphin, Konsole, Kate, Ark, Spectacle, Gwenview und Okular. Wenn du weitere Apps benötigst, findest du sie in **Discover**, wo du Flatpaks aus Flathub für dein Benutzerkonto installieren und aktualisieren kannst. Sollte die Liste einmal leer sein, prüfe deine Internetverbindung und öffne Discover erneut. Mit `flatpak remotes --user` kannst du bei Bedarf nachsehen, welche Quellen für dein Konto eingerichtet sind.

![Discover auf dem installierten Plasma-Desktop (Build 27)](docs/screenshots/TuxOS-20261217202918-desktop.webp)

## Wie bekomme ich Updates?

Für Aktualisierungen gibt es zwei Anlaufstellen: **Tuxupdate** kümmert sich um dein System, während du deine Apps über Discover auf dem neuesten Stand hältst. Anders als bei einem herkömmlichen Debian wird das unveränderliche Basissystem als Ganzes aktualisiert, statt einzelne Systempakete mit apt zu aktualisieren. Durch die beiden System-Slots kannst du bei Bedarf zur vorherigen vorhandenen Version zurückkehren, ohne dabei deine persönlichen Dateien und Einstellungen zurückzusetzen.

![Tuxupdate alpha8 – Systemupdate (Build 32)](docs/screenshots/TuxOS-20261217213544-tuxupdate.webp)

Der [Build-Workflow](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) erstellt Images bei relevanten Änderungen, manuell und jeden Montag. Der öffentliche Updatekanal ist noch nicht freigegeben.

## Hilfe und Lizenzen

Wir freuen uns, wenn du TuxOS ausprobierst und deine Erfahrungen mit uns teilst. Falls etwas nicht wie erwartet funktioniert, kannst du [einen Fehler melden](https://github.com/LiohMoeller/TuxOS/issues). Gib bitte die Image-Version und die Fehlermeldung an, damit wir dir möglichst gut weiterhelfen können, und entferne vor dem Teilen persönliche Daten aus den Protokollen.

Weitere Informationen: [Architektur](docs/architecture.md) · [Sicherheit](docs/security.md) · [Testnachweise](docs/validation.md)

Der eigene Code steht unter [GPL-3.0-or-later](LICENSE). Die [Bildnachweise](branding/CREDITS) nennen die Herkunft und Lizenzen des Weltraum-Artworks und der Icons.

Weitere Projekte: [Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate)

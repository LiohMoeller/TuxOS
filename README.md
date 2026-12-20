# TuxOS

**Dein Computer. Mit Linux.**

Deutsch · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md)

Mit TuxOS möchten wir dir die Freiheit von Linux auf deinen Computer bringen. Dazu verbinden wir **KDE Plasma** mit einer unveränderlichen Basis aus Debian Sid. Dein Desktop läuft unter Wayland und lässt sich ganz nach deinen Wünschen gestalten. Über Discover kannst du zusätzliche Apps als Flatpaks in deinem eigenen Benutzerkonto installieren, während dein persönliches Verzeichnis durch LUKS2 geschützt ist.

Vielleicht kennst du bereits Tuxphone, unser Linux-System für Smartphones. TuxOS ist das Gegenstück für deinen Computer und teilt mit Tuxphone sowohl die technische Grundlage als auch das Updateprogramm Tuxupdate. Dabei bleibt dein Computer ganz für sich nutzbar: Du brauchst weder ein Smartphone noch ein Onlinekonto oder einen Cloud-Dienst.

## TuxOS herunterladen

| Plattform | Stand |
| --- | --- |
| Intel- und AMD-PCs (64 Bit, UEFI) | In Entwicklung |

Sobald die erste ISO freigegeben ist, findest du sie zusammen mit den Prüfsummen auf der [Release-Seite](https://github.com/LiohMoeller/TuxOS/releases).

> [!WARNING]
> TuxOS befindet sich in einer frühen Entwicklungsphase. Es gibt noch keine freigegebene ISO. Der Installer akzeptiert derzeit nur die eigens dafür eingerichtete virtuelle Testplatte. **Bei der Installation wird das gesamte Ziellaufwerk gelöscht.** Verwende noch keinen Arbeitsrechner.

## TuxOS mit dem grafischen Installer installieren

Wenn du TuxOS installieren möchtest, öffne auf dem Live-Desktop die Anwendung **TuxOS installieren**. Der grafische Assistent begleitet dich Schritt für Schritt durch die Einrichtung.

Die folgenden Originalaufnahmen stammen aus dem erfolgreichen [Build 104](https://github.com/LiohMoeller/TuxOS/actions/runs/50674920732). Die Startseite ist auf Deutsch, die weiteren Schritte zeigen das englische Testsystem. Die Angaben zu Laufwerk und Benutzerkonto sind Beispiele.

### 1. Sprache wählen

Wähle deine Sprache. Auf der Willkommensseite stellt dir der Assistent TuxOS vor und führt dich durch die weiteren Schritte.

![Sprache wählen (Build 104)](docs/screenshots/installer-104/installer-de.png)

### 2. Tastatur einrichten

Wähle die Belegung deiner physischen Tastatur und prüfe im Eingabefeld, ob Buchstaben, Zahlen und Sonderzeichen wie erwartet funktionieren.

![Tastatur einrichten (Build 104)](docs/screenshots/installer-104/keyboard.png)

### 3. Region und Zeit einstellen

Wähle die passende Region und Zeitzone, damit Datum, Zahlen und Uhrzeit richtig angezeigt werden. Für die Schweiz kannst du zum Beispiel die passende deutsche oder französische Region wählen.

![Region und Zeit einstellen (Build 104)](docs/screenshots/installer-104/region.png)

### 4. Ziellaufwerk auswählen

Wähle für die aktuelle Testversion die leere virtuelle SSD. Prüfe besonders sorgfältig die Laufwerksbezeichnung und die Grösse. **Die Installation löscht sämtliche Daten auf dem gewählten Laufwerk.**

![Ziellaufwerk auswählen (Build 104)](docs/screenshots/installer-104/drive.png)

### 5. Dein Benutzerkonto erstellen

Gib deinen Namen, Benutzernamen und einen Namen für den Computer ein. Wähle ein langes, einzigartiges Passwort, mit dem du dich später anmeldest und gleichzeitig dein LUKS2-verschlüsseltes Home-Verzeichnis entsperrst.

![Dein Benutzerkonto erstellen (Build 104)](docs/screenshots/installer-104/account.png)

### 6. Alles überprüfen

Nimm dir Zeit, die Zusammenfassung zu lesen. Kontrolliere insbesondere das Ziellaufwerk und bestätige ausdrücklich, dass es vollständig gelöscht werden darf. Erst danach startet die Installation.

![Alles überprüfen (Build 104)](docs/screenshots/installer-104/review.png)

### 7. TuxOS installieren

Der Assistent prüft die Signaturen und richtet das System ein. Lass den Computer eingeschaltet und entferne das Installationsmedium noch nicht.

![TuxOS installieren (Build 104)](docs/screenshots/installer-104/installation.png)

### 8. Neu starten

Sobald die Installation erfolgreich abgeschlossen ist, starte den Computer neu und entferne das Installationsmedium. Danach kannst du dich mit deinem neuen Benutzerkonto anmelden.

![Neu starten (Build 104)](docs/screenshots/installer-104/complete.png)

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

## Für Entwickler und Tester: TuxOS in QEMU ausprobieren

[Builds und Testresultate](https://github.com/LiohMoeller/TuxOS/actions) · [QEMU-Aufnahmen aus Build 32](https://github.com/LiohMoeller/TuxOS/actions/runs/50163060542)

**Test-ISO für QEMU (AMD64):** [Aktuelle CI-Builds](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml). Wähle einen erfolgreichen, höchstens zwei Tage alten Lauf und lade unter „Artifacts“ das Archiv `unqualified-ci-media` herunter (GitHub-Anmeldung erforderlich). Es enthält die ISO und die Prüfdateien. Die Artefakte verfallen nach zwei Tagen. Nur für isolierte QEMU-Test-VMs; keine freigegebene ISO.


Du kannst den Desktop und den grafischen Installer in einer virtuellen Maschine ausprobieren. Für unsere Tests verwenden wir einen virtuellen AMD64-Rechner mit UEFI, zwei CPU-Kernen, 6 GiB RAM und einer leeren virtuellen SSD mit 64 GiB. Die tatsächliche Mindestgrösse hängt vom Image ab.

Die [Bauanleitung](docs/build.md) erklärt, wie du ein Testimage erstellst und Signaturen sowie SHA-256-Prüfsummen überprüfst. Ein mitgeliefertes Testzertifikat allein belegt keine Herkunft.

Starte die virtuelle Maschine mit der ISO als optischem Laufwerk. Wähle **TuxOS ausprobieren oder installieren**. Änderungen am Live-System gehen beim Ausschalten verloren.


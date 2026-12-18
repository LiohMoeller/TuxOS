# TuxOS Alpha 1 – Release-Vorbereitung

**Geplanter Name:** TuxOS 0.1.0 Alpha 1  
**Geplante Zielplattform:** AMD64 / x86-64  
**Geplanter Distributionsweg:** zunächst ausschliesslich als VM-Testversion (QEMU/OVMF)  
**Status:** Vorbereitung – noch nicht zur Veröffentlichung freigegeben

## Referenzstand

- Erfolgreicher Systembuild: [Build 35](https://github.com/LiohMoeller/TuxOS/actions/runs/50261124669)
- Getesteter System-Commit: `7f7307b6a7bd5b020f2a8fd1e6fbf9d6aef1436c`
- Aktueller Dokumentationsstand auf `main`: `eeef9b4efd6f5ba9fccd0894e0a6506969ca8b45`
- Build 35 enthält den getesteten Systemstand; die nachfolgenden Änderungen auf `main` betreffen nur Dokumentation.

## Was Build 35 nachweislich bestanden hat

- Debian Sid Desktop-Image erstellt.
- Live-Start unter UEFI/OVMF in QEMU.
- Plasma-Startbereitschaft erkannt.
- Kirigami-Installer durchlaufen; alle acht angebotenen Sprachen umgeschaltet.
- Installationsablauf auf einer eigens erzeugten virtuellen 64-GiB-Platte durchlaufen.
- Erststart und Anmeldung getestet.
- Tuxupdate und Discover gestartet.
- Update-Staging, Update, Ablehnung eines Updates und Rollback geprüft.
- CI-Artefakte erzeugt: `unqualified-ci-media`, `signed-ota-test-set`, `vm-evidence`.

## Harte Freigabesperren

### 1. Keine Hardwarefreigabe

Der aktuelle Build wird mit `TUXOS_VM_TEST=1` erstellt. Die VM-Teststeuerung ist Teil des Installations- und Abnahmepfads. `docs/security.md` hält ausdrücklich fest, dass der Installer nur für das markierte QEMU-VirtIO-Testlaufwerk freigegeben ist und kein physisches Gerät freigegeben ist.

Daher muss jede erste Alpha-Veröffentlichung klar als **QEMU/VM-Testversion** gekennzeichnet sein. Keine Empfehlung zur Installation auf einem echten PC und keine Behauptung einer Hardwarefreigabe. Eine spätere Hardwarefreigabe benötigt eine eigene Sicherheitsprüfung des privilegierten Installationspfads, einschliesslich unabhängiger Bestätigung und Schutz vor konkurrierenden Gerätezugriffen.

### 2. CI-Signaturen sind keine Release-Vertrauensbasis

Die Build-Pipeline erzeugt pro Lauf kurzlebige EFI- und GPG-Schlüssel. Die privaten Schlüssel bleiben im temporären CI-Container. Das ist für die CI-Tests sinnvoll, aber kein dauerhaftes Release-Vertrauensmodell.

Vor einem öffentlichen Release muss eine separate Release-Signieridentität eingerichtet werden. Ihr öffentlicher Schlüssel/Fingerprint muss unabhängig und dauerhaft veröffentlicht werden. Private Schlüssel dürfen weder in Git noch in Build-Artefakten oder Logs landen. Der Release-Workflow muss bei fehlenden oder nicht passenden Schlüsseln hart abbrechen.

### 3. Downloadgrösse / Hosting

Das Artefakt `unqualified-ci-media` von Build 35 hat 2,161,320,001 Bytes und ist damit grösser als die in `docs/build.md` dokumentierte 2-GiB-Grenze für ein einzelnes GitHub-Release-Asset.

Vor dem Release ist ein belastbarer Downloadweg festzulegen. Möglich sind ein geeigneter externer Objektspeicher oder ein verifizierter Split-/Mehrteildownload mit dokumentierter Wiederzusammensetzung. Die Signatur und Prüfsummen müssen das zusammengesetzte Originalmedium verifizieren. Ein blosses Umbenennen oder unkontrolliertes Aufteilen ist nicht ausreichend.

### 4. Release-Build und unabhängige Verifikation

Build 35 ist ein CI-Testlauf, kein Release. Der Release-Kandidat muss nach Einrichtung des Release-Prozesses frisch und reproduzierbar genug für die festgelegte Build-Policy erstellt werden. Zu prüfen sind mindestens:

- exakter Quellcommit und Build-Metadaten;
- ISO-Dateisatz und SHA-256-Prüfsummen;
- Zertifikatsfingerprint und Signatur des Medienmanifests;
- EFI-/UKI-Signaturen;
- signiertes systemd-sysupdate-Manifest und alle OTA-Dateien;
- VM-Boot und Installer-Test aus exakt dem Release-Kandidaten;
- Download nach Veröffentlichung erneut abrufen und verifizieren.

Keine Freigabe, wenn ein Prüfschritt fehlt oder fehlschlägt.

## Geplanter Veröffentlichungsumfang

Wenn alle Sperren erfüllt sind:

- Titel: **TuxOS 0.1.0 Alpha 1**
- Kennzeichnung: **Pre-release / experimentell / VM-Testversion**
- Architektur: AMD64
- Unterstützte Umgebung: QEMU mit UEFI/OVMF
- Enthalten: Debian Sid, KDE Plasma 6 / Wayland, Kirigami-Installer, systemd-sysupdate-basierte Update-/Rollback-Funktionen
- Nicht zugesichert: Installation auf physischer Hardware, Secure-Boot-Vertrauen auf Standard-PCs, produktiver Einsatz oder Datenverlustfreiheit.

Die Release Notes müssen eine deutliche Warnung enthalten, nur isolierte virtuelle Maschinen mit leerer virtueller Testplatte zu verwenden. Keine persönlichen Daten oder produktiven Systeme verwenden.

## Checkliste

- [x] Erfolgreichen CI-Referenzbuild identifiziert (Build 35).
- [x] QEMU-Installations- und Update-Testresultate geprüft.
- [x] CI-Artefakte und deren Ablaufzeit geprüft.
- [x] Hardwarefreigabe als nicht vorhanden dokumentiert.
- [x] CI-Testsignierung von Release-Vertrauen abgegrenzt.
- [x] Hosting-Grössenproblem dokumentiert.
- [ ] Dauerhafte Release-Signieridentität einrichten und unabhängig verifizieren.
- [ ] Release-Workflow mit expliziten Schutzprüfungen implementieren.
- [ ] Downloadhosting für das vollständige Medium festlegen.
- [ ] Frischen Alpha-Release-Kandidaten bauen.
- [ ] Signaturen, Prüfsummen, OTA-Dateien und VM-Test unabhängig verifizieren.
- [ ] Erst danach Alpha 1 als Pre-release veröffentlichen und Downloads nachprüfen.

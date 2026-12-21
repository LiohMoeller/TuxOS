# Build und Tests

Verwende eine isolierte, leere AMD64-Build-VM mit KVM, mindestens 8 GiB RAM und 40 GiB freiem Platz. Die Docker-Option --privileged gibt dem Image-Build umfassende Rechte auf der Build-VM. Nutze dafür ausschliesslich geprüften Code. Übernimm keine fremden Caches oder Signierschlüssel.

```sh
git clone https://github.com/LiohMoeller/TuxOS.git
cd TuxOS
python3 -m unittest discover -v
docker run --rm -v "$PWD/tools:/tests:ro" debian:sid bash /tests/transfer-test
docker run --rm -v "$PWD:/src" -w /src debian:sid bash tools/sysupdated
docker run --rm --privileged -e TUXOS_VM_TEST=1 -v "$PWD:/src" -w /src debian:sid bash scripts/build
python3 tests/boot.py
```

Für den letzten Schritt müssen qemu-system-x86, OVMF mit 4-MiB-Firmware und der Zugriff auf /dev/kvm vorhanden sein. Der Test erzeugt seine virtuelle Platte im temporären Verzeichnis und verwirft sie beim Beenden. Die Kennung TUXOSTEST ist ausschliesslich für diese Datei reserviert. Ohne TUXOS_VM_TEST fehlt die Teststeuerung des Assistenten.

## Integrität

```sh
tools/verify-media dist "$FINGERPRINT"
```

Setze FINGERPRINT auf den vollständigen SHA256-Fingerabdruck aus einer unabhängig überprüften Quelle. Im CI-Test ist das der Wert aus dem zugehörigen Buildprotokoll. Python ab 3.11 und OpenSSL sind erforderlich. Das Werkzeug prüft das Zertifikat, die RSA-Signatur des Manifests, den exakten Dateisatz im Manifest, sämtliche SHA256-Prüfsummen sowie Version, Zielarchitektur und Commit. Brich bei einem Fehler ab. Ein mitgelieferter Testschlüssel allein belegt keine Herkunft.

Das Verzeichnis work/ota enthält Systemimage, Hashbaum, Kernel, Initramfs, Starteintrag, SHA256SUMS und dessen OpenPGP-Signatur. Prüfen mit `gpgv --keyring "$PWD/work/update-key.gpg" work/ota/SHA256SUMS.gpg work/ota/SHA256SUMS` aus dem Projektverzeichnis.

## CI

Der Hauptworkflow läuft montags um 04.15 UTC und auf manuellen Aufruf. Push-Builds können den am selben UTC-Tag gebauten, unveränderten mkosi-Verzeichnisbaum verwenden. Die Signierschlüssel entstehen erst danach. Ein frischer Clone ohne Cache ist der Referenzbuild. Die Pakete kommen aus dem rollenden Sid-Archiv. Mit dem Versionsstempel allein ist ein Image nicht bitgenau rekonstruierbar.

Die Jobs für die Kirigami-Oberfläche, den signierten Transfer und die systemd-Erweiterung sind getrennt. Die VM startet eine separate QA-ISO aus demselben Build mit identischem SquashFS und Verity-Baum; die öffentliche ISO ohne QA-Automatisierung wird zusätzlich von optischem Medium und USB bis zum Plasma-Live-Desktop gestartet. Build- und Testjobs besitzen nur Lesezugriff auf den Quellcode; allein der explizite Alpha-Publisher bekommt Schreibzugriff auf Releases. Ein erfolgreiches gewöhnliches CI-Artefakt ist noch keine Freigabe. Für grosse ISOs teilt die Alpha-Veröffentlichung das unveränderte signierte ISO in einzelne GitHub-Assets unter 2 GiB; der ursprüngliche signierte SHA256-Wert gilt nach dem Zusammenfügen.

## Dauerhafte TuxOS-Signierschlüssel

Die einmalige Einrichtung auf dem eigenen Linux-Rechner ist in
[ota/README.md](../ota/README.md) beschrieben. Ein expliziter manueller Build
auf main mit `persistent_signing=true` verwendet die verifizierten,
fest hinterlegten öffentlichen Fingerabdrücke und die separaten TuxOS-Schlüssel.
Alle automatischen CI-Builds verwenden weiterhin kurzlebige Testschlüssel.
Die signierte Qualifikation veröffentlicht standardmässig kein OTA. Die explizit freigegebene erste Alpha nutzt die normalen Prüfungen und anschliessend den öffentlichen Feed ota-amd64-bls-v1, siehe ota/README.md.

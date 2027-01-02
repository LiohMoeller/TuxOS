# SSH für die Fehlersuche / SSH for troubleshooting

Wie bei Tuxphone ist SSH standardmässig ausgeschaltet. Der SSH-Server ist
nur nach dem manuellen Start erreichbar. Passwort- und Root-Anmeldung sind
in der TuxOS-Standardkonfiguration deaktiviert. Verwende ein vertrauenswürdiges
lokales Netz.

1. Melde dich zunächst lokal an, damit dein verschlüsseltes Home geöffnet ist.
   Kopiere ausschliesslich den öffentlichen SSH-Schlüssel vom anderen Rechner
   als `~/client.pub` nach TuxOS. Vergleiche den Fingerabdruck mit dem Original
   (`ssh-keygen -lf ~/client.pub`). Wenn er übereinstimmt, hinterlege den Schlüssel:

   ```sh
   install -d -m 700 ~/.ssh
   touch ~/.ssh/authorized_keys
   chmod 600 ~/.ssh/authorized_keys
   cat ~/client.pub >> ~/.ssh/authorized_keys
   ```

2. Nur auf einer älteren, per OTA aktualisierten Installation, falls
   `systemctl is-enabled ssh.service` noch `masked` meldet, entferne die
   alte Sperre einmalig bewusst: `sudo systemctl unmask ssh.service`.
   Der Socket bleibt deaktiviert. Das entfernt keine Schlüssel oder Daten.

3. Starte den Server: `sudo systemctl start ssh.service`. Erst beim Start werden
   fehlende individuelle Host-Schlüssel erzeugt. Vergleiche vor dem ersten
   Zugriff den ED25519-Fingerabdruck (`ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`).
   Verbinde dich auf dem anderen Rechner mit `ssh benutzername@tuxos-ip`.

4. Stoppe SSH mit `sudo systemctl stop ssh.service`. Der manuelle Start richtet
   keinen automatischen Start beim Neustart ein. Für erneuten Zugriff öffne
   dein Home durch lokale Anmeldung und starte SSH erneut.

Die persönlichen Schlüssel und `authorized_keys` bleiben im verschlüsselten
Home. Die individuellen Host-Schlüssel liegen unter /etc/ssh auf dem nicht
verschlüsselten Systemdatenträger. Die OTA-Konfiguration erhält bereits
bestehende lokale Anpassungen und Schlüssel. Prüfe eine selbst geänderte
SSH-Konfiguration vor der Aktivierung.

---

SSH is off by default as on Tuxphone. The default TuxOS configuration
requires a public key and disables root and password logins. Use a trusted
local network.

1. Log in locally first to unlock your encrypted home. Copy only the public
   SSH key from the other computer to TuxOS as `~/client.pub`, verify its
   fingerprint (`ssh-keygen -lf ~/client.pub`) against the original, and add
   it using the commands above.
2. After an OTA from an older TuxOS release only, if
   `systemctl is-enabled ssh.service` reports `masked`, explicitly run
   `sudo systemctl unmask ssh.service` once. This leaves the socket disabled.
3. Run `sudo systemctl start ssh.service`. Missing unique host keys are created
   on start. Check `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub` and compare
   the fingerprint when connecting from your other computer with
   `ssh username@tuxos-ip`.
4. Run `sudo systemctl stop ssh.service` when done. Starting it this way does
   not enable SSH on reboot. Unlock your home locally before starting it again.

Your private user keys and authorized keys remain in your encrypted home.
Machine-specific host keys live under /etc/ssh on the unencrypted system
volume. OTA preserves existing local SSH configuration and key material. Check
custom configurations before activating SSH.

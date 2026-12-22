"""Report pending or blocked boot maintenance once per graphical login."""
import os
from pathlib import Path
import time

MESSAGES = {
    "de": ("Beim nächsten Neustart prüft TuxOS die neuen Startdateien.",
           "TuxOS hat die Aktualisierung der Startdateien angehalten. Prüfe den Systembericht vor einem Firmware-Update."),
    "en": ("TuxOS will check the new boot files at the next restart.",
           "TuxOS paused the boot file update. Check the system log before updating firmware."),
    "fr": ("TuxOS vérifiera les nouveaux fichiers de démarrage au prochain redémarrage.",
           "TuxOS a suspendu la mise à jour du démarrage. Consultez le journal avant de mettre à jour le micrologiciel."),
    "it": ("TuxOS verificherà i nuovi file di avvio al prossimo riavvio.",
           "Aggiornamento dei file di avvio sospeso. Consulta il registro di sistema prima di aggiornare il firmware."),
    "es": ("TuxOS comprobará los nuevos archivos de arranque en el próximo reinicio.",
           "Actualización del arranque en pausa. Revisa el registro del sistema antes de actualizar el firmware."),
    "nl": ("TuxOS controleert de nieuwe opstartbestanden bij de volgende herstart.",
           "De opstartupdate is gepauzeerd. Controleer het systeemlogboek voordat je de firmware bijwerkt."),
    "pt": ("O TuxOS verificará os novos arquivos de inicialização ao reiniciar.",
           "Atualização de inicialização suspensa. Consulte o registro do sistema antes de atualizar o firmware."),
    "ja": ("次回の再起動時に新しい起動ファイルを確認します。",
           "起動ファイルの更新を保留しました。ファームウェアの更新前にシステムログを確認してください。"),
}


def main():
    if not any(word.startswith("tuxos.slot=") for word in Path("/proc/cmdline").read_text().split()):
        return
    report = Path("/run/tuxos-efi-status")
    for _ in range(90):
        if report.is_file():
            break
        time.sleep(2)
    else:
        return
    status = report.read_text().strip()
    if status == "current":
        return
    import dbus
    language = (os.getenv("LC_MESSAGES") or os.getenv("LANG", "en"))[:2]
    message = MESSAGES.get(language, MESSAGES["en"])[int(status == "blocked")]
    service = "org.freedesktop.Notifications"
    bus = dbus.SessionBus()
    obj = bus.get_object(service, "/org/freedesktop/Notifications")
    api = dbus.Interface(obj, service)
    api.Notify("TuxOS", 0, "tuxos", "TuxOS · Secure Boot", message, [], {}, -1)


if __name__ == "__main__":
    main()

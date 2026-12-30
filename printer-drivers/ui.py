#!/usr/bin/python3
"""Unprivileged graphical entry point; the privileged helper accepts bytes only."""
import hashlib
import json
import locale
import os
from pathlib import Path
import struct
import subprocess

CATALOG = Path(__file__).resolve().parent / "catalog.json"
MAX = 32 * 1024 * 1024
# title, instruction, settings, native, discovery, qualified, browse, consent,
# choose, digest failure, install success, error, remove, remove confirmation.
WORDS = {
    "en": ("Printer Drivers", "Try IPP/AirPrint or a built-in driver in the printer settings first.",
           "Open printer settings", "Built in", "Not yet qualified", "Optional", "Open manufacturer's support page?",
           "Have you downloaded the official file yourself and accepted the manufacturer's license? Continue only if you agree.",
           "Select the downloaded driver file", "This file is not the qualified manufacturer archive.",
           "Driver installed. Open printer settings and add the printer.", "The driver operation failed.",
           "Remove optional driver", "Remove this optional driver? Existing printer queues are not deleted."),
    "de": ("Druckertreiber", "Versuche zuerst IPP/AirPrint oder einen integrierten Treiber in den Druckereinstellungen.",
           "Druckereinstellungen öffnen", "Integriert", "Noch nicht qualifiziert", "Optional", "Supportseite des Herstellers öffnen?",
           "Hast du die offizielle Datei selbst heruntergeladen und die Herstellerlizenz akzeptiert? Fahre nur fort, wenn du der Lizenz zustimmst.",
           "Heruntergeladene Treiberdatei auswählen", "Diese Datei ist nicht das qualifizierte Herstellerarchiv.",
           "Treiber installiert. Öffne die Druckereinstellungen und füge den Drucker hinzu.", "Der Treibervorgang ist fehlgeschlagen.",
           "Optionalen Treiber entfernen", "Diesen optionalen Treiber entfernen? Vorhandene Druckerwarteschlangen bleiben erhalten."),
    "fr": ("Pilotes d’impression", "Essayez d’abord IPP/AirPrint ou un pilote intégré dans les paramètres.",
           "Ouvrir les paramètres", "Intégré", "Non qualifié", "Facultatif", "Ouvrir le site d’assistance du fabricant ?",
           "Avez-vous téléchargé le fichier officiel et accepté la licence du fabricant ? Continuez uniquement si vous l’acceptez.",
           "Sélectionnez le fichier du pilote", "Ce fichier ne correspond pas à l’archive qualifiée.",
           "Pilote installé. Ajoutez l’imprimante dans les paramètres.", "L’opération a échoué.",
           "Supprimer le pilote facultatif", "Supprimer ce pilote ? Les files d’impression existantes sont conservées."),
    "it": ("Driver di stampa", "Prova prima IPP/AirPrint o un driver integrato nelle impostazioni.",
           "Apri impostazioni stampante", "Integrato", "Non qualificato", "Opzionale", "Aprire il supporto del produttore?",
           "Hai scaricato il file ufficiale e accettato la licenza del produttore? Continua solo se acconsenti.",
           "Seleziona il file del driver", "Il file non corrisponde all’archivio qualificato.",
           "Driver installato. Aggiungi la stampante dalle impostazioni.", "Operazione non riuscita.",
           "Rimuovi driver opzionale", "Rimuovere questo driver? Le code di stampa rimangono."),
    "es": ("Controladores de impresión", "Prueba primero IPP/AirPrint o un controlador integrado en los ajustes.",
           "Abrir ajustes de impresora", "Integrado", "Sin cualificar", "Opcional", "¿Abrir el soporte del fabricante?",
           "¿Has descargado el archivo oficial y aceptado la licencia del fabricante? Continúa solo si estás de acuerdo.",
           "Selecciona el archivo del controlador", "El archivo no coincide con el archivo cualificado.",
           "Controlador instalado. Añade la impresora en los ajustes.", "La operación ha fallado.",
           "Eliminar controlador opcional", "¿Eliminar este controlador? Se conservan las colas existentes."),
    "nl": ("Printerstuurprogramma’s", "Probeer eerst IPP/AirPrint of een ingebouwd stuurprogramma in de instellingen.",
           "Printerinstellingen openen", "Ingebouwd", "Niet gekwalificeerd", "Optioneel", "Ondersteuning van fabrikant openen?",
           "Heb je het officiële bestand zelf gedownload en de licentie aanvaard? Ga alleen verder als je akkoord gaat.",
           "Kies het stuurprogrammabestand", "Dit is niet het gekwalificeerde fabrikantarchief.",
           "Stuurprogramma geïnstalleerd. Voeg de printer toe in de instellingen.", "De bewerking is mislukt.",
           "Optioneel stuurprogramma verwijderen", "Dit stuurprogramma verwijderen? Bestaande wachtrijen blijven behouden."),
    "pt": ("Drivers de impressão", "Primeiro, tente IPP/AirPrint ou um driver integrado nas configurações.",
           "Abrir configurações da impressora", "Integrado", "Não qualificado", "Opcional", "Abrir o suporte do fabricante?",
           "Você baixou o arquivo oficial e aceitou a licença do fabricante? Continue somente se concordar.",
           "Selecione o arquivo do driver", "Este não é o arquivo qualificado do fabricante.",
           "Driver instalado. Adicione a impressora nas configurações.", "A operação falhou.",
           "Remover driver opcional", "Remover este driver? As filas existentes serão preservadas."),
    "ja": ("プリンタードライバー", "まずプリンター設定で IPP/AirPrint または内蔵ドライバーを試してください。",
           "プリンター設定を開く", "内蔵", "未検証", "追加", "メーカーのサポートページを開きますか？",
           "公式ファイルをご自身でダウンロードし、メーカーのライセンスに同意しましたか？同意した場合のみ続けてください。",
           "ドライバーファイルを選択", "検証済みのメーカー提供ファイルと一致しません。",
           "インストールしました。プリンター設定から追加してください。", "操作に失敗しました。",
           "追加ドライバーを削除", "このドライバーを削除しますか？既存の印刷キューは保持されます。"),
}

def words():
    lang = (locale.getlocale()[0] or os.environ.get("LANG", "en")).split("_")[0]
    return WORDS.get(lang, WORDS["en"])

def dialog(*args, capture=False):
    return subprocess.run(["/usr/bin/kdialog", "--title", words()[0], *args],
                          capture_output=capture, text=True)

def settings():
    subprocess.Popen(["/usr/bin/kcmshell6", "kcm_printer_manager"], start_new_session=True)

def open_page(page):
    if page.startswith("https://"):
        subprocess.Popen(["/usr/bin/xdg-open", page], start_new_session=True)

def selected_bytes(artifact):
    result = dialog("--getopenfilename", str(Path.home()), "*.deb *.tar.gz", capture=True)
    if result.returncode:
        return None
    path = Path(result.stdout.rstrip("\n"))
    # Unprivileged input, bounded and hash-pinned before crossing polkit.
    if not path.is_file():
        return None
    with path.open("rb") as f:
        data = f.read(MAX + 1)
    if len(data) > MAX or hashlib.sha256(data).hexdigest() != artifact["sha256"]:
        raise ValueError(words()[9])
    return data

def manage(driver, operation, data=None):
    result = subprocess.run(["/usr/bin/pkexec", "--disable-internal-agent",
                             "/usr/lib/tuxos/printer-drivers/manage", operation, driver["id"]],
                            input=data, capture_output=True)
    if result.returncode:
        # Polkit cancellation requires no error popup.
        if result.returncode != 126:
            dialog("--error", words()[11] + "\n" + result.stderr.decode("utf-8", "replace")[:500])
        return False
    return True

def main():
    t = words()
    catalog = json.loads(CATALOG.read_text())["drivers"]
    items = ["settings", t[2]]
    for driver in catalog:
        status = {"native": t[3], "discovery": t[4], "qualified": t[5]}[driver["status"]]
        items += [driver["id"], f'{driver["title"]} — {status}']
    selected = dialog("--menu", t[1], *items, capture=True)
    if selected.returncode:
        return
    key = selected.stdout.strip()
    if key == "settings":
        settings()
        return
    driver = next((d for d in catalog if d["id"] == key), None)
    if driver is None:
        return
    if driver["status"] == "native":
        dialog("--msgbox", t[1] + "\n" + ", ".join(driver["models"]))
        settings()
        return
    if driver["status"] != "qualified":
        if dialog("--yesno", t[4] + "\n" + t[6]).returncode == 0:
            open_page(driver["source_page"])
        return
    choice = dialog("--menu", driver["title"], "install", t[5], "remove", t[12], capture=True)
    if choice.returncode:
        return
    if choice.stdout.strip() == "remove":
        if dialog("--yesno", t[13]).returncode == 0:
            manage(driver, "remove")
        return
    if dialog("--yesno", t[6]).returncode == 0:
        open_page(driver["source_page"])
    if dialog("--yesno", t[8] + "\n" + t[7] + "\n" + driver["license_reference"]).returncode:
        return
    payload = bytearray()
    try:
        for item in driver["artifacts"]:
            data = selected_bytes(item)
            if data is None:
                return
            payload.extend(struct.pack(">I", len(data)))
            payload.extend(data)
    except (OSError, ValueError):
        dialog("--error", t[9])
        return
    if manage(driver, "install", bytes(payload)):
        dialog("--msgbox", t[10])
        settings()

if __name__ == "__main__":
    main()

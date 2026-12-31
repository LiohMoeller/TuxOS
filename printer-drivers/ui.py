#!/usr/bin/python3
"""Unprivileged graphical entry point; the privileged helper accepts bytes only."""
import hashlib
import json
import locale
import os
import re
from pathlib import Path
import struct
import subprocess

CATALOG = Path(__file__).resolve().parent / "catalog.json"
MANAGE = Path("/usr/lib/tuxos/printer-drivers/manage")
STATE = Path("/var/lib/tuxos/printer-drivers")
RUNTIME = Path("/run/tuxos-printer-drivers")
OS_RELEASE = Path("/usr/lib/os-release")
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

# active, disabled, install, explicit no proprietary support, exact free model,
# Brother guidance, discovery support. Keep model names unchanged.
EXTRA = {
    "en": ("Active","Disabled / inactive","Install optional driver","Manufacturer driver not available in TuxOS.",
           "For Epson ET-2715 select Epson ET-2710 Series from the built-in ESC/P-R driver if IPP is unavailable.",
           "For Brother DCP-J4120DW try network IPP/AirPrint first. The older manufacturer packages are not yet supported.",
           "Manufacturer support"),
    "de": ("Aktiv","Deaktiviert / inaktiv","Optionalen Treiber installieren","Herstellertreiber in TuxOS noch nicht verfügbar.",
           "Wähle für den Epson ET-2715 den integrierten ESC/P-R-Treiber Epson ET-2710 Series, falls IPP nicht verfügbar ist.",
           "Versuche beim Brother DCP-J4120DW zuerst Netzwerk-IPP/AirPrint. Die älteren Herstellerpakete werden noch nicht unterstützt.",
           "Hersteller-Support"),
    "fr": ("Actif","Désactivé / inactif","Installer le pilote facultatif","Pilote du fabricant indisponible dans TuxOS.",
           "Pour Epson ET-2715, choisissez Epson ET-2710 Series du pilote intégré ESC/P-R si IPP est indisponible.",
           "Pour Brother DCP-J4120DW, essayez d’abord IPP/AirPrint en réseau. Les anciens paquets ne sont pas encore pris en charge.",
           "Assistance du fabricant"),
    "it": ("Attivo","Disattivato / inattivo","Installa driver opzionale","Driver del produttore non disponibile in TuxOS.",
           "Per Epson ET-2715 scegli Epson ET-2710 Series dal driver ESC/P-R integrato se IPP non è disponibile.",
           "Per Brother DCP-J4120DW prova prima IPP/AirPrint in rete. I vecchi pacchetti del produttore non sono ancora supportati.",
           "Supporto del produttore"),
    "es": ("Activo","Desactivado / inactivo","Instalar controlador opcional","Controlador del fabricante no disponible en TuxOS.",
           "Para Epson ET-2715, selecciona Epson ET-2710 Series del controlador ESC/P-R integrado si IPP no está disponible.",
           "Para Brother DCP-J4120DW, prueba primero IPP/AirPrint en red. Los paquetes antiguos aún no son compatibles.",
           "Soporte del fabricante"),
    "nl": ("Actief","Uitgeschakeld / inactief","Optioneel stuurprogramma installeren","Stuurprogramma van fabrikant niet beschikbaar in TuxOS.",
           "Kies voor Epson ET-2715 het ingebouwde ESC/P-R-stuurprogramma Epson ET-2710 Series als IPP niet beschikbaar is.",
           "Probeer voor Brother DCP-J4120DW eerst IPP/AirPrint via het netwerk. De oude pakketten worden nog niet ondersteund.",
           "Ondersteuning fabrikant"),
    "pt": ("Ativo","Desativado / inativo","Instalar driver opcional","Driver do fabricante indisponível no TuxOS.",
           "Para Epson ET-2715, selecione Epson ET-2710 Series no driver ESC/P-R integrado se IPP não estiver disponível.",
           "Para Brother DCP-J4120DW, tente primeiro IPP/AirPrint pela rede. Os pacotes antigos ainda não são compatíveis.",
           "Suporte do fabricante"),
    "ja": ("有効","無効 / 非アクティブ","追加ドライバーをインストール","メーカーのドライバーは TuxOS で未対応です。",
           "Epson ET-2715 で IPP が利用できない場合は内蔵 ESC/P-R の Epson ET-2710 Series を選択してください。",
           "Brother DCP-J4120DW はまずネットワーク IPP/AirPrint をお試しください。古いメーカー製パッケージは未対応です。",
           "メーカーサポート"),
}

def language():
    lang = (locale.getlocale()[0] or os.environ.get("LANG", "en")).split("_")[0]
    return lang if lang in WORDS else "en"

def current_version(osrelease=OS_RELEASE):
    try:
        lines=osrelease.read_text().splitlines()
        version=[line.split("=",1)[1] for line in lines if line.startswith("VERSION_ID=")]
        image=[line.split("=",1)[1] for line in lines if line.startswith("IMAGE_VERSION=")]
        if "ID=tuxos" in lines and len(version)==1 and image==version and re.fullmatch(r"[0-9]{14}",version[0]):
            return version[0]
    except OSError:
        pass
    return None

def stored_ids(state=STATE):
    result=set()
    try:
        for version in state.iterdir():
            if version.is_symlink() or not version.is_dir() or not re.fullmatch(r"[0-9]{14}",version.name):
                continue
            for item in version.iterdir():
                if not item.is_symlink() and item.is_dir() and re.fullmatch(r"[a-z][a-z0-9-]{0,47}",item.name):
                    result.add(item.name)
    except OSError:
        pass
    return result

def prepared_ids(version, runtime=RUNTIME):
    try:
        metadata=json.loads((runtime/"status.json").read_text())
        if metadata.get("schema")==1 and metadata.get("host")==version:
            return set(metadata["prepared"])
    except (OSError,ValueError,KeyError,TypeError):
        pass
    return set()

def model_ids():
    try:
        result=subprocess.run(["/usr/sbin/lpinfo","-m"],capture_output=True,text=True,timeout=12,check=True)
        return {line.split()[0] for line in result.stdout.splitlines() if line.strip()}
    except (OSError,subprocess.SubprocessError):
        return set()

def entries(catalog, installed):
    result=list(catalog)
    known={d["id"] for d in result}
    # Safe recovery/removal even when a formerly supported ID is no longer
    # enumerated in the catalog. Never enable installation from local state.
    for key in sorted(installed-known):
        result.append({"id":key,"title":key,"status":"withdrawn","models":[]})
    return result

def status_label(driver, installed, prepared, models):
    t=words(); x=EXTRA[language()]
    if driver["status"]=="native":
        return t[3]
    if driver["id"] in installed:
        if (driver["status"]=="qualified" and driver["id"] in prepared and
                bool(driver.get("cups_model_tokens")) and set(driver["cups_model_tokens"])<=models):
            return x[0]
        return x[1]
    return t[5] if driver["status"]=="qualified" else t[4]

def driver_guidance(driver):
    t=words(); x=EXTRA[language()]
    if driver["id"]=="epson-escpr" and driver["status"]=="native":
        return x[4]
    if driver["id"]=="brother-dcpj4120dw" and driver["status"]!="qualified":
        return x[5]
    if driver["status"]!="qualified":
        return x[3]
    return t[1]

def menu_actions(driver, installed, management):
    t=words(); x=EXTRA[language()]
    items=["settings",t[2]]
    if driver.get("source_page"):
        items += ["support",x[6]]
    if management and driver["status"]=="qualified":
        items += ["install",x[2]]
    if management and driver["id"] in installed:
        items += ["remove",t[12]]
    return items


def words():
    return WORDS[language()]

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
                             str(MANAGE), operation, driver["id"]],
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
    installed=stored_ids()
    catalog=entries(catalog,installed)
    management=MANAGE.is_file() and os.access(MANAGE,os.X_OK)
    prepared=prepared_ids(current_version()) if installed else set()
    models=model_ids() if prepared else set()
    items = ["settings", t[2]]
    for driver in catalog:
        label=status_label(driver,installed,prepared,models)
        items += [driver["id"], f'{driver["title"]} — {label}']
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
    choice = dialog("--menu", driver_guidance(driver), *menu_actions(driver,installed,management), capture=True)
    if choice.returncode:
        return
    action=choice.stdout.strip()
    if action=="settings":
        settings()
        return
    if action=="support":
        if driver.get("source_page") and dialog("--yesno", t[6]).returncode == 0:
            open_page(driver["source_page"])
        return
    if action=="remove":
        if management and driver["id"] in installed and dialog("--yesno",t[13]).returncode==0:
            manage(driver,"remove")
        return
    if action!="install" or not management or driver["status"]!="qualified":
        return
    if driver.get("source_page") and dialog("--yesno", t[6]).returncode == 0:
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

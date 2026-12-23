#!/usr/bin/python3
"""Keep Debian apt available for inspection, without mutating TuxOS's base."""
import os
from pathlib import Path
import re
import sys

MESSAGES = {
    "en": "TuxOS updates the base system as a complete, protected image.\nInstall apps with Discover and update the system with Tuxupdate.\nYou can still use apt to look up packages.",
    "de": "TuxOS aktualisiert das Basissystem als vollständiges, geschütztes Systemabbild.\nInstalliere Apps über Discover und aktualisiere dein System mit Tuxupdate.\nPaketabfragen mit apt sind weiterhin möglich.",
    "fr": "TuxOS met à jour le système de base sous forme d’image complète et protégée.\nInstalle tes applications avec Discover et mets le système à jour avec Tuxupdate.\nTu peux toujours consulter les paquets avec apt.",
    "it": "TuxOS aggiorna il sistema di base come immagine completa e protetta.\nInstalla le app con Discover e aggiorna il sistema con Tuxupdate.\nPuoi continuare a consultare i pacchetti con apt.",
    "es": "TuxOS actualiza el sistema base como una imagen completa y protegida.\nInstala aplicaciones con Discover y actualiza el sistema con Tuxupdate.\nPuedes seguir consultando los paquetes con apt.",
    "nl": "TuxOS werkt het basissysteem bij als een complete, beschermde systeemimage.\nInstalleer apps met Discover en werk het systeem bij met Tuxupdate.\nJe kunt nog steeds pakketten opzoeken met apt.",
    "pt": "O TuxOS atualiza o sistema base como uma imagem completa e protegida.\nInstale aplicativos com o Discover e atualize o sistema com o Tuxupdate.\nVocê ainda pode consultar pacotes com o apt.",
    "ja": "TuxOS は保護された完全なシステムイメージとして基本システムを更新します。\nアプリは Discover でインストールし、システムは Tuxupdate で更新してください。\napt によるパッケージの検索や確認は引き続き利用できます。",
}
# Permit only positively identified inspection operations of the real Debian tools.
QUERY = {
    "apt": {"list", "search", "show", "depends", "rdepends", "policy", "why", "why-not", "changelog", "download"},
    "apt-get": {"check", "changelog", "download", "indextargets"},
}
DISPLAY_TOGGLES = {
    "--quiet", "--all-versions", "--no-all-versions", "--installed",
    "--upgradable", "--manual-installed", "--names-only", "--full",
    "--verbose-versions", "--no-pager", "--no-list-cleanup",
    "--no-install-recommends", "--no-install-suggests", "--assume-yes",
}
HELP = {"-h", "--help", "-v", "--version"}

def language(env):
    for name in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        for value in env.get(name, "").split(":"):
            candidate = re.split(r"[_\-.@]", value.lower(), maxsplit=1)[0]
            if candidate in MESSAGES:
                return candidate
    return "en"

def permitted(name, args):
    if name not in QUERY:
        return False
    # Handle common no-value display flags before the command. Refuse unknown
    # or configuration-changing options instead of guessing their arity.
    if not args or all(arg in HELP or arg in DISPLAY_TOGGLES or re.fullmatch(r"-q{1,3}", arg) for arg in args):
        return True
    for arg in args:
        if arg == "--":
            return False
        if arg in DISPLAY_TOGGLES or arg in HELP or re.fullmatch(r"-q{1,3}", arg):
            continue
        if arg.startswith("-"):
            return False
        return arg in QUERY[name]
    return False

def main():
    name = Path(sys.argv[0]).name
    if not permitted(name, sys.argv[1:]):
        print(MESSAGES[language(os.environ)], file=sys.stderr)
        return 100  # apt's normal error code, preserving shell/script semantics.
    real = "/usr/lib/tuxos/debian-apt/" + name
    os.execv(real, [name, *sys.argv[1:]])

if __name__ == "__main__":
    sys.exit(main())

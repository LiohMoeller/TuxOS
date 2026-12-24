#!/bin/bash
# CI-only: capture the actual installed module in a disposable X11 session.
set -euo pipefail
out=${1:?output directory}
mkdir -p "$out"
export QT_QUICK_BACKEND=software QT_QPA_PLATFORM=xcb LANG=de_DE.UTF-8 LANGUAGE=de
export QT_QUICK_CONTROLS_STYLE=org.kde.desktop QT_QPA_PLATFORMTHEME=kde QT_STYLE_OVERRIDE=Breeze XDG_CURRENT_DESKTOP=KDE KDE_SESSION_VERSION=6
export XDG_RUNTIME_DIR="$(mktemp -d)"
chmod 700 "$XDG_RUNTIME_DIR"
# Match the actual TuxOS default from config/desktop, not the generic Xvfb
# colour palette. Only the disposable QA account's configuration is changed.
mkdir -p "$HOME/.config"
sed -n '/^cat >\/etc\/xdg\/kdeglobals <<KDE$/,/^KDE$/p' config/desktop | sed '1d;$d' >"$HOME/.config/kdeglobals"
test "$(kreadconfig6 --file kdeglobals --group General --key ColorScheme)" = BreezeDark
plasma-apply-colorscheme BreezeDark
pid=
cleanup() { if [[ -n "$pid" ]]; then kill "$pid" 2>/dev/null || :; wait "$pid" 2>/dev/null || :; fi; rm -rf "$XDG_RUNTIME_DIR"; }
trap cleanup EXIT
start() {
    kcmshell6 kcm_tuxos_backup >"$out/kcm-review.log" 2>&1 &
    pid=$!
    for ((i=0;i<60;i++)); do
        wid=$(xdotool search --onlyvisible --pid "$pid" 2>/dev/null | tail -1 || :)
        if [[ -z "$wid" ]]; then wid=$(xdotool search --onlyvisible --name 'Datensicherung|Backup' 2>/dev/null | tail -1 || :); fi
        if [[ -n "$wid" ]]; then break; fi
        kill -0 "$pid"
        sleep .3
    done
    test -n "$wid"
    xdotool windowsize "$wid" 900 760
    xdotool windowfocus "$wid"
    sleep 2
}
capture() {
    import -window "$wid" "$out/$1.png"
    identify "$out/$1.png"
}
click_text() {
    local image=$1 label=$2 location
    location=$(tesseract "$image" stdout -l deu tsv 2>/dev/null | python3 -c '
import csv,sys
from collections import defaultdict
lines=defaultdict(list)
for r in csv.DictReader(sys.stdin,delimiter="\t"):
 if r.get("text","").strip():
  lines[(r["block_num"],r["par_num"],r["line_num"])].append(r)
wanted=sys.argv[1].casefold().split()
for row in lines.values():
 tokens=[x["text"].casefold() for x in row]
 for i in range(len(tokens)-len(wanted)+1):
  if tokens[i:i+len(wanted)] != wanted: continue
  match=row[i:i+len(wanted)]
  x0=min(int(x["left"]) for x in match); y0=min(int(x["top"]) for x in match)
  x1=max(int(x["left"])+int(x["width"]) for x in match); y1=max(int(x["top"])+int(x["height"]) for x in match)
  print((x0+x1)//2,(y0+y1)//2); sys.exit(0)
sys.exit(1)
' "$label") || { echo "Could not locate UI label: $label"; return 1; }
    read -r x y <<<"$location"
    xdotool mousemove --window "$wid" "$x" "$y" click 1
    sleep 2
}
stop() { kill "$pid" 2>/dev/null || :; wait "$pid" 2>/dev/null || :; pid=; }
start
capture 01-backup-start
if click_text "$out/01-backup-start.png" "Hilfe"; then
    capture 01-help
    xdotool key Escape
    sleep 1
fi
# Use OCR to locate the actual localized native button, then a real pointer.
if click_text "$out/01-backup-start.png" "Datensicherung einrichten"; then
    capture 02-setup-review
fi
stop
# Real repository and snapshot, not a mocked UI. The QA account is disposable.
repo=$(mktemp -d /tmp/TuxOS-Backup-XXXXXX)
mkdir -p "$HOME/Dokumente" "$HOME/Bilder"
printf 'Beispieldokument\n' >"$HOME/Dokumente/Willkommen.txt"
printf 'Other folder\n' >"$HOME/Bilder/Beispiel.txt"
printf '{"action":"configure","mode":"new","kind":"local","local":"%s","password":"disposable-qa-only"}\n' "$repo" | /usr/bin/python3 -I /usr/lib/tuxos/backupctl.py
printf '{"action":"backup"}\n' | /usr/bin/python3 -I /usr/lib/tuxos/backupctl.py
start
capture 03-backup-ready
click_text "$out/03-backup-ready.png" "Dateien wiederherstellen"
sleep 3
capture 04-restore-snapshot
if cmp -s "$out/03-backup-ready.png" "$out/04-restore-snapshot.png"; then
    click_text "$out/03-backup-ready.png" "Dateien wiederherstellen"
    sleep 3
    capture 04-restore-snapshot
fi
! cmp -s "$out/03-backup-ready.png" "$out/04-restore-snapshot.png"
# The backup date now opens the personal checkbox tree directly.
# Expand the genuine test folder using its rendered label.
click_text "$out/04-restore-snapshot.png" "Dokumente"
sleep 3
capture 05-restore-browse
! cmp -s "$out/04-restore-snapshot.png" "$out/05-restore-browse.png"
tree_text=$(tesseract "$out/05-restore-browse.png" stdout -l deu --psm 11 2>/dev/null)
grep -Fi "Dokumente" <<<"$tree_text"
grep -Fi "Willkommen" <<<"$tree_text"
grep -Fi "Bilder" <<<"$tree_text"
stop

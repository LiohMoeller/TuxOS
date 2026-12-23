#!/bin/bash
# CI-only: capture the actual installed module in a disposable X11 session.
set -euo pipefail
out=${1:?output directory}
mkdir -p "$out"
export QT_QUICK_BACKEND=software QT_QPA_PLATFORM=xcb LANG=de_DE.UTF-8 LANGUAGE=de
export QT_QUICK_CONTROLS_STYLE=org.kde.desktop QT_QPA_PLATFORMTHEME=kde QT_STYLE_OVERRIDE=Breeze XDG_CURRENT_DESKTOP=KDE KDE_SESSION_VERSION=6
export XDG_RUNTIME_DIR="$(mktemp -d)"
chmod 700 "$XDG_RUNTIME_DIR"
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
wanted=sys.argv[1].casefold()
for row in lines.values():
 if wanted in " ".join(x["text"] for x in row).casefold():
  x0=min(int(x["left"]) for x in row); y0=min(int(x["top"]) for x in row)
  x1=max(int(x["left"])+int(x["width"]) for x in row); y1=max(int(x["top"])+int(x["height"]) for x in row)
  print((x0+x1)//2,(y0+y1)//2); break
else: sys.exit(1)
' "$label") || { echo "Could not locate UI label: $label"; return 1; }
    read -r x y <<<"$location"
    xdotool mousemove --window "$wid" "$x" "$y" click 1
    sleep 2
}
stop() { kill "$pid" 2>/dev/null || :; wait "$pid" 2>/dev/null || :; pid=; }
start
capture 01-backup-start
# Use OCR to locate the actual localized native button, then a real pointer.
if click_text "$out/01-backup-start.png" "Datensicherung einrichten"; then
    capture 02-setup-review
fi
stop
# Real repository and snapshot, not a mocked UI. The QA account is disposable.
repo=$(mktemp -d /tmp/TuxOS-Backup-XXXXXX)
mkdir -p "$HOME/Dokumente"
printf 'Beispieldokument\n' >"$HOME/Dokumente/Willkommen.txt"
printf '{"action":"configure","mode":"new","kind":"local","local":"%s","password":"disposable-qa-only"}\n' "$repo" | /usr/bin/python3 -I /usr/lib/tuxos/backupctl.py
printf '{"action":"backup"}\n' | /usr/bin/python3 -I /usr/lib/tuxos/backupctl.py
start
capture 03-backup-ready
if click_text "$out/03-backup-ready.png" "Dateien wiederherstellen"; then
    sleep 3
    capture 04-restore-snapshot
    if click_text "$out/04-restore-snapshot.png" "Sicherung durchsuchen"; then
        sleep 3
        capture 05-restore-browse
    fi
fi
stop

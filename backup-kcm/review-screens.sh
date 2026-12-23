#!/bin/bash
# CI-only: capture the actual installed module in a disposable X11 session.
set -euo pipefail
out=${1:?output directory}
mkdir -p "$out"
export QT_QUICK_BACKEND=software QT_QPA_PLATFORM=xcb LANG=de_DE.UTF-8 LANGUAGE=de
export XDG_RUNTIME_DIR="$(mktemp -d)"
chmod 700 "$XDG_RUNTIME_DIR"
pid=
cleanup() { if [[ -n "$pid" ]]; then kill "$pid" 2>/dev/null || :; wait "$pid" 2>/dev/null || :; fi; rm -rf "$XDG_RUNTIME_DIR"; }
trap cleanup EXIT
start() {
    kcmshell6 kcm_tuxos_backup >"$out/kcm-review.log" 2>&1 &
    pid=$!
    for ((i=0;i<60;i++)); do
        wid=$(xdotool search --onlyvisible --name 'Datensicherung|Backup' 2>/dev/null | tail -1 || :)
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
stop() { kill "$pid" 2>/dev/null || :; wait "$pid" 2>/dev/null || :; pid=; }
start
capture 01-backup-start
# Use a real pointer on the top action; only present this capture after inspection.
xdotool mousemove --window "$wid" 450 180 click 1
sleep 1
capture 02-setup-review
stop
# Real repository and snapshot, not a mocked UI. The QA account is disposable.
repo=$(mktemp -d /tmp/TuxOS-Backup-XXXXXX)
mkdir -p "$HOME/Dokumente"
printf 'Beispieldokument\n' >"$HOME/Dokumente/Willkommen.txt"
printf '{"action":"configure","mode":"new","kind":"local","local":"%s","password":"disposable-qa-only"}\n' "$repo" | /usr/bin/python3 -I /usr/lib/tuxos/backupctl.py
printf '{"action":"backup"}\n' | /usr/bin/python3 -I /usr/lib/tuxos/backupctl.py
start
capture 03-backup-ready
stop

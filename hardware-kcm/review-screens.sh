#!/bin/bash
# Actual native Plasma module in a disposable Debian Sid desktop session.
# No mocked detection or injected device state; no installed TuxOS claim.
set -euo pipefail
out=${1:?output directory}
mkdir -p "$out"
export QT_QUICK_BACKEND=software QT_QPA_PLATFORM=xcb
export QT_QUICK_CONTROLS_STYLE=org.kde.desktop QT_QPA_PLATFORMTHEME=kde QT_STYLE_OVERRIDE=Breeze XDG_CURRENT_DESKTOP=KDE KDE_SESSION_VERSION=6
export XDG_RUNTIME_DIR="$(mktemp -d)"
chmod 700 "$XDG_RUNTIME_DIR"
mkdir -p "$HOME/.config"
sed -n '/^cat >\/etc\/xdg\/kdeglobals <<KDE$/,/^KDE$/p' config/desktop | sed '1d;$d' >"$HOME/.config/kdeglobals"
plasma-apply-colorscheme BreezeDark
/usr/bin/python3 -I /usr/lib/tuxos/hardwaredrivers.py >"$out/observed-hardware.json"
pid=
cleanup() { if [[ -n "$pid" ]]; then kill "$pid" 2>/dev/null || :; wait "$pid" 2>/dev/null || :; fi; rm -rf "$XDG_RUNTIME_DIR"; }
trap cleanup EXIT
for language in de en; do
    if [[ "$language" == de ]]; then export LANG=de_DE.UTF-8 LANGUAGE=de; else export LANG=en_US.UTF-8 LANGUAGE=en; fi
    systemsettings kcm_tuxos_hardwaredrivers >"$out/systemsettings-$language.log" 2>&1 &
    pid=$!
    wid=
    for ((i=0;i<100;i++)); do
        wid=$(xdotool search --onlyvisible --pid "$pid" 2>/dev/null | tail -1 || :)
        if [[ -n "$wid" ]]; then break; fi
        kill -0 "$pid"
        sleep .3
    done
    test -n "$wid"
    xdotool windowsize "$wid" 1160 860
    xdotool windowfocus "$wid"
    sleep 5
    kill -0 "$pid"
    import -window "$wid" "$out/hardwaredrivers-$language.png"
    identify "$out/hardwaredrivers-$language.png"
    if [[ "$language" == de ]]; then
        tesseract "$out/hardwaredrivers-$language.png" stdout -l deu --psm 11 >"$out/rendered-de.txt" 2>/dev/null
        grep -Fi 'Hardwaretreiber' "$out/rendered-de.txt"
        grep -Fi 'Drucker' "$out/rendered-de.txt"
        grep -Fi 'Grafik' "$out/rendered-de.txt"
    else
        tesseract "$out/hardwaredrivers-$language.png" stdout -l eng --psm 11 >"$out/rendered-en.txt" 2>/dev/null
        grep -Fi 'Hardware Drivers' "$out/rendered-en.txt"
        grep -Fi 'Printers' "$out/rendered-en.txt"
        grep -Fi 'Graphics' "$out/rendered-en.txt"
    fi
    ! grep -Ei 'failed to load|is not a type|module .* is not installed|ReferenceError|TypeError|Cannot assign|Cannot override' "$out/systemsettings-$language.log"
    kill "$pid"; wait "$pid" || :; pid=
    sleep 1
done

# Disposable native peripheral VM only. The test medium is separate from the
# signed production images and contains exclusively repository-owned QA data.
# Only the exact disposable bind is executable. Never remount /run or /usr
# itself and never introduce a production mount/policy override.
printer_qa_check_exec_bind() {
    target=$1
    options=$(findmnt -M "$target" -n -o OPTIONS)
    printf 'QA printer executable bind %s: %s\n' "$target" "$options"
    for flag in ro nosuid nodev; do
        case ",$options," in *,"$flag",*) ;; *) return 1 ;; esac
    done
    case ",$options," in *,noexec,*) return 1 ;; esac
    test "$(stat -c %u "$target")" = 0
}
printer_qa_setup() {
    test "$(cat /sys/class/dmi/id/product_name)" = TUXOS-CI
    test -f "$inbox/peripheral-native-mode"
    qa_source=$inbox/printer-qa
    qa_state=/var/lib/tuxos/qa-printer-fixture
    qa_overlay=/run/qa-printer-overlay
    qa_model=canon-tuxos-qa.ppd
    qa_helper=/usr/lib/tuxos/printer-drivers/manage
    (cd "$qa_source" && sha256sum --strict -c SHA256SUMS)
    test ! -e "$qa_helper"
    test ! -e /usr/lib/systemd/system/cups.service.d/60-tuxos-printer-drivers.conf
    test ! -e /usr/lib/tuxos/printer-drivers/prepare-coordinator.py
    test ! -e /usr/lib/systemd/system/tuxos-printer-drivers-prepare.service
    test ! -e /usr/share/polkit-1/rules.d/40-tuxos-printer-admin.rules
    python3 -I -c 'import json; assert all(d["status"] not in ("qualified","withdrawn") for d in json.load(open("/usr/lib/tuxos/printer-drivers/catalog.json"))["drivers"])'
    findmnt -T /usr -n -o SOURCE,FSTYPE,OPTIONS >/run/qa-printer-base.before
    mkdir -m 755 "$qa_overlay"
    cmp "$qa_source/ui.py" /usr/lib/tuxos/printer-drivers/ui.py
    install -m 644 "$qa_source/driverctl.py" "$qa_source/ui.py" "$qa_source/prepare-coordinator.py" "$qa_overlay/"
    install -m 644 "$qa_source/printer-qa-failure.py" "$qa_overlay/"
    install -m 755 "$qa_source/manage" "$qa_overlay/manage"
    if test "$1" = initial; then
        mkdir -m 700 "$qa_state"
        mkdir -p "$qa_state/pkg/DEBIAN" "$qa_state/pkg/usr/share/cups/model"
        printf 'Package: tuxos-printer-qa\nVersion: 1\nArchitecture: amd64\nMaintainer: TuxOS QA\nDescription: Synthetic printer test\n' >"$qa_state/pkg/DEBIAN/control"
        install -m 644 "$qa_source/printer-qa.ppd" "$qa_state/pkg/usr/share/cups/model/$qa_model"
        dpkg-deb --root-owner-group --build "$qa_state/pkg" "$qa_state/fixture.deb"
        python3 -I - "$qa_state" "$qa_model" <<'PY'
import hashlib,json,pathlib,struct,sys
root=pathlib.Path(sys.argv[1]); model=sys.argv[2]
sha=lambda b: hashlib.sha256(b).hexdigest()
path="usr/share/cups/model/"+model
archive=(root/"fixture.deb").read_bytes()
catalog={"schema":1,"drivers":[{
  "id":"canon-ij","title":"TuxOS QA Printer Extension","status":"qualified",
  "models":["TuxOS synthetic QA only"],"license_reference":"Synthetic repository test fixture",
  "qualification_evidence":"Disposable native test; no actual vendor driver",
  "cups_model_tokens":[model],
  "host_files_sha256":{"usr/sbin/cupsd":sha(pathlib.Path("/usr/sbin/cupsd").read_bytes())},
  "artifacts":[{"sha256":sha(archive),"package":"tuxos-printer-qa","version":"1",
   "architecture":"amd64","files":{path:{"to":path,"mode":420,"sha256":sha((root/"pkg"/path).read_bytes())}}}]}]}
(root/"catalog.json").write_text(json.dumps(catalog))
(root/"framed").write_bytes(struct.pack(">I",len(archive))+archive)
PY
    fi
    install -m 644 "$qa_state/catalog.json" "$qa_overlay/catalog.json"
    mount --bind "$qa_overlay" /usr/lib/tuxos/printer-drivers
    mount -o remount,bind,ro,nosuid,nodev,exec /usr/lib/tuxos/printer-drivers
    printer_qa_check_exec_bind /usr/lib/tuxos/printer-drivers
    test "$(stat -c '%u:%a' "$qa_helper")" = 0:755
    cmp "$qa_source/manage" "$qa_helper"
    cmp "$qa_source/driverctl.py" /usr/lib/tuxos/printer-drivers/driverctl.py
    rc=0
    "$qa_helper" invalid invalid || rc=$?
    test "$rc" -eq 2
    cmp "$qa_source/prepare-coordinator.py" /usr/lib/tuxos/printer-drivers/prepare-coordinator.py
    mkdir -p /run/systemd/system/cups.service.d
    python3 -I "$qa_source/render-dropin.py" "$qa_state/catalog.json" /run/systemd/system/cups.service.d/60-tuxos-printer-drivers.conf
    install -m 644 "$qa_source/tuxos-printer-drivers-prepare.service" /run/systemd/system/
    if test "$1" = initial; then
        mkdir /run/qa-printer-policy
        cp -a /usr/share/polkit-1/actions/. /run/qa-printer-policy/
        install -m 644 "$qa_source/org.tuxos.printer-drivers.policy" /run/qa-printer-policy/
        mount --bind /run/qa-printer-policy /usr/share/polkit-1/actions
        mount -o remount,bind,ro /usr/share/polkit-1/actions
        # Reproduce the production identity-selection rule byte for byte.
        # It is not an authorization grant or a QA-only policy exception.
        mkdir /run/qa-printer-rules
        cp -a /usr/share/polkit-1/rules.d/. /run/qa-printer-rules/
        install -m 644 "$qa_source/admin.rules" /run/qa-printer-rules/40-tuxos-printer-admin.rules
        mount --bind /run/qa-printer-rules /usr/share/polkit-1/rules.d
        mount -o remount,bind,ro /usr/share/polkit-1/rules.d
        systemctl restart polkit.service
        pkaction --action-id org.tuxos.printer-drivers.manage >/dev/null
    fi
    systemctl daemon-reload
    systemctl restart cups.service
}
printer_qa_install() {
    # Insist that the real helper executes and rejects the ordinary user;
    # an OS noexec/permission error must not masquerade as authorization.
    rc=0
    denial=$(runuser -u nobody -- "$qa_helper" install canon-ij <"$qa_state/framed" 2>&1) || rc=$?
    printf '%s\n' "$denial"
    test "$rc" -eq 1
    test "$denial" = 'Printer driver operation failed: Administrator authorization required'
    # Real authorization through the same fixed pkexec helper used by the UI.
    # The installed administrator enters their test password via native polkit.
    install -o astronaut -g "$(id -gn astronaut)" -m 600 "$qa_state/framed" "$home/qa-printer-frame"
    user_session systemd-run --user --unit=qa-printer-install --property=Type=exec /bin/sh -c '
        set -eu
        if /usr/bin/pkexec --disable-internal-agent /usr/lib/tuxos/printer-drivers/manage install canon-ij <"$HOME/qa-printer-frame" >"$HOME/qa-printer-output" 2>&1; then
            touch "$HOME/qa-printer-installed"
        else
            rc=$?
            printf "%s\n" "$rc" >"$HOME/qa-printer-failed"
            exit "$rc"
        fi
        rm "$HOME/qa-printer-frame"
    '
    echo QA_PERIPHERAL_DRIVER_AUTH
    # Fail early on actual pkexec/helper exit and preserve diagnostics in
    # guest serial before the host's longer bounded wait ends.
    for n in $(seq 1 300); do
        if test -f "$home/qa-printer-installed" || test -f "$home/qa-printer-failed"; then break; fi
        sleep 1
    done
    if ! test -f "$home/qa-printer-installed" || test -f "$home/qa-printer-failed"; then
        echo 'Printer transaction failed or timed out'
        if test -f "$home/qa-printer-failed"; then printf 'pkexec exit: '; cat "$home/qa-printer-failed"; fi
        if test -f "$home/qa-printer-output"; then tail -c 16384 "$home/qa-printer-output"; fi
        user_session systemctl --user status qa-printer-install.service --no-pager || :
        systemctl status tuxos-printer-drivers-prepare.service cups.service --no-pager || :
        journalctl _UID="$(id -u astronaut)" _SYSTEMD_USER_UNIT=qa-printer-install.service --no-pager -n 80 || :
        journalctl -u tuxos-printer-drivers-prepare.service -u cups.service --no-pager -n 100 || :
        exit 1
    fi
    if test -f "$home/qa-printer-output"; then tail -c 16384 "$home/qa-printer-output"; fi
    rm -f "$home/qa-printer-installed" "$home/qa-printer-output"
    echo QA_PERIPHERAL_DRIVER_REAL_INSTALL
}
printer_qa_assert_active() {
    systemctl is-active --quiet cups.service
    test ! -e "/usr/share/cups/model/$qa_model"
    findmnt -T /usr -n -o SOURCE,FSTYPE,OPTIONS >/run/qa-printer-base.after
    cmp /run/qa-printer-base.before /run/qa-printer-base.after
    cupspid=$(systemctl show cups.service --property=MainPID --value)
    test "$cupspid" -gt 0
    nsenter -t "$cupspid" -m -- test -f "/usr/share/cups/model/$qa_model"
    expected_ppd=$(sha256sum "$qa_source/printer-qa.ppd" | cut -d' ' -f1)
    mounted_ppd=$(nsenter -t "$cupspid" -m -- sha256sum "/usr/share/cups/model/$qa_model" | cut -d' ' -f1)
    test "$mounted_ppd" = "$expected_ppd"
    user_session timeout 120 lpinfo -m >/run/qa-printer-models
    grep -F "$qa_model TuxOS QA Printer Extension" /run/qa-printer-models
    for driver in brlaser hpcups escpr gutenprint; do grep -i -m1 "$driver" /run/qa-printer-models; done
}
printer_qa_assert_inactive() {
    systemctl is-active --quiet cups.service
    cupspid=$(systemctl show cups.service --property=MainPID --value)
    test "$cupspid" -gt 0
    ! nsenter -t "$cupspid" -m -- test -e "/usr/share/cups/model/$qa_model"
    user_session timeout 120 lpinfo -m >/run/qa-printer-models
    ! grep -F "$qa_model" /run/qa-printer-models
    for driver in brlaser hpcups escpr gutenprint; do grep -i -m1 "$driver" /run/qa-printer-models; done
}
# Each call uses an independent host IPP spool and disposable queue.
printer_qa_print() {
    qa_port=$1
    qa_queue=$2
    user_session timeout 45 lpadmin -h /run/cups/cups.sock -p "$qa_queue" -E -v "ipp://10.0.2.2:$qa_port/ipp/print" -m everywhere </dev/null
    user_session lpstat -v "$qa_queue" | grep -F "ipp://10.0.2.2:$qa_port/ipp/print"
    test -s /usr/share/cups/data/testprint
    user_session lp -d "$qa_queue" -t "$qa_queue" /usr/share/cups/data/testprint
    for n in $(seq 1 90); do
        pending=$(user_session lpstat -o "$qa_queue")
        test -n "$pending" || break
        sleep 1
    done
    test -z "$pending"
    user_session lpadmin -h /run/cups/cups.sock -x "$qa_queue" </dev/null
}
printer_qa_auto_restart() {
    test "$(cat /sys/class/dmi/id/product_name)" = TUXOS-CI
    test -f "$inbox/peripheral-native-mode"
    # Record actual packaged unit and installed manager, never override Restart.
    systemd --version | head -1
    dpkg-query -W cups-daemon systemd
    cat /usr/lib/systemd/system/cups.service
    systemctl show cups.service -p FragmentPath -p Restart -p NRestarts -p After -p Requires -p ExecStartPre
    test "$(systemctl show cups.service -p Restart --value)" = on-failure
    old_pid=$(systemctl show cups.service -p MainPID --value)
    old_restarts=$(systemctl show cups.service -p NRestarts --value)
    test "$old_pid" -gt 0
    test "$(readlink -f "/proc/$old_pid/exe")" = /usr/sbin/cupsd
    test -z "$(lpstat -o)"
    # Hold old inode via a QA-only hard link so inode recycling cannot fake
    # a fresh raw image after the autonomous restart.
    runtime=/run/tuxos-printer-drivers
    ln "$runtime/tuxos-canon-ij.raw" /run/qa-printer-before-restart.raw
    ln "$runtime/status.json" /run/qa-printer-before-restart.status
    kill -KILL "$old_pid"
    new_pid=0
    for n in $(seq 1 130); do
        new_pid=$(systemctl show cups.service -p MainPID --value)
        if test "$new_pid" -gt 0 && test "$new_pid" != "$old_pid" && systemctl is-active --quiet cups.service; then break; fi
        sleep 1
    done
    test "$new_pid" -gt 0
    test "$new_pid" != "$old_pid"
    test "$(systemctl show cups.service -p NRestarts --value)" -gt "$old_restarts"
    test "$(stat -c %d:%i "$runtime/tuxos-canon-ij.raw")" != "$(stat -c %d:%i /run/qa-printer-before-restart.raw)"
    test "$(stat -c %d:%i "$runtime/status.json")" != "$(stat -c %d:%i /run/qa-printer-before-restart.status)"
    rm /run/qa-printer-before-restart.raw /run/qa-printer-before-restart.status
    printer_qa_assert_active
    printer_qa_print 8633 TuxOSQAAutoRestart
    echo QA_PERIPHERAL_DRIVER_AUTO_RESTART
}
printer_qa_fault() {
    test "$(cat /sys/class/dmi/id/product_name)" = TUXOS-CI
    test -f "$inbox/peripheral-native-mode"
    fault=$1
    port=$2
    queue=$3
    fault_dir=/run/systemd/system/tuxos-printer-drivers-prepare.service.d
    fault_drop="$fault_dir/99-printer-qa-failure.conf"
    mkdir -p "$fault_dir"
    test ! -e "$fault_drop"
    runtime=/run/tuxos-printer-drivers
    # Deliberately seed stale exact paths, but never mount these bytes.
    # Real coordinator must clear them before any preparation attempt.
    # Atomic replacement preserves the old mounted image inode until CUPS
    # stops; never truncate the backing file of a running service.
    printf 'stale QA sentinel' >"$runtime/.qa-stale"
    mv -f "$runtime/.qa-stale" "$runtime/tuxos-canon-ij.raw"
    printf 'stale QA status' >"$runtime/.qa-stale"
    mv -f "$runtime/.qa-stale" "$runtime/status.json"
    printf '[Service]\nExecStart=\nExecStart=/usr/bin/python3 -I /usr/lib/tuxos/printer-drivers/printer-qa-failure.py %s\n' "$fault" >"$fault_drop"
    systemctl daemon-reload
    systemctl restart cups.service
    printer_qa_assert_inactive
    test ! -e "$runtime/tuxos-canon-ij.raw"
    test ! -L "$runtime/tuxos-canon-ij.raw"
    test ! -e "$runtime/status.json"
    test ! -L "$runtime/status.json"
    test -z "$(find "$runtime" -maxdepth 1 -name '.build-*' -print -quit)"
    journalctl -u tuxos-printer-drivers-prepare.service -b --no-pager -n 30 > /run/qa-printer-fault-journal
    grep -F "QA_PREPARE_FAULT_$fault" /run/qa-printer-fault-journal
    if test "$fault" = timeout; then
        # Must be the actual sandboxed systemd oneshot timing out, not a
        # synthetic nonzero exit or a host-side wait limit.
        grep -Ei "start operation timed out|Failed with result ['\"]timeout['\"]" /run/qa-printer-fault-journal
        ! grep -F "QA timeout control was not terminated" /run/qa-printer-fault-journal
        builder_state=$(systemctl show tuxos-printer-drivers-prepare.service -p ActiveState --value)
        case "$builder_state" in inactive|failed) ;; *) exit 1 ;; esac
    fi
    printer_qa_print "$port" "$queue"
    rm "$fault_drop"
    systemctl daemon-reload
    echo "QA_PERIPHERAL_DRIVER_FAULT_$fault"
}
printer_qa_fault_recovery() {
    printer_qa_fault missing 8634 TuxOSQAMissing
    printer_qa_fault partial 8635 TuxOSQAPartial
    printer_qa_fault failure 8636 TuxOSQAFailure
    printer_qa_fault timeout 8637 TuxOSQATimeout
    systemctl restart cups.service
    printer_qa_assert_active
    printer_qa_print 8638 TuxOSQARecovered
    echo QA_PERIPHERAL_DRIVER_FAULT_RECOVERY
}
printer_qa_tamper() {
    cache=/var/lib/tuxos/printer-drivers/$VERSION_ID/canon-ij
    test -f "$cache/artifact-000.bin"
    printf 'tampered bytes' >"$cache/artifact-000.bin"
    printf 'forged raw image' >"$cache/tuxos-canon-ij.raw"
    systemctl restart cups.service
    printer_qa_assert_inactive
    test ! -e /run/tuxos-printer-drivers/tuxos-canon-ij.raw
    rm "$cache/tuxos-canon-ij.raw"
    install -m 600 "$qa_state/fixture.deb" "$cache/artifact-000.bin"
    systemctl restart cups.service
    printer_qa_assert_active
    echo QA_PERIPHERAL_DRIVER_TAMPER_REJECTED
}
printer_qa_withdraw_remove() {
    # A later signed catalog could withdraw a driver. Simulate only within the
    # read-only QA bind; the signed production catalog is never changed.
    printf '{"schema":1,"drivers":[]}\n' >"$qa_overlay/catalog.json"
    systemctl daemon-reload
    systemctl restart cups.service
    printer_qa_assert_inactive
    "$qa_helper" remove canon-ij
    test ! -d "/var/lib/tuxos/printer-drivers/$VERSION_ID/canon-ij"
    test ! -e /run/tuxos-printer-drivers/tuxos-canon-ij.raw
    printer_qa_assert_inactive
}

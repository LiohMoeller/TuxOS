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
    test ! -e /usr/lib/systemd/system-generators/tuxos-printer-drivers
    test ! -e /usr/lib/systemd/system/tuxos-printer-drivers-prepare.service
    test ! -e /usr/share/polkit-1/rules.d/40-tuxos-printer-admin.rules
    python3 -I -c 'import json; assert all(d["status"] not in ("qualified","withdrawn") for d in json.load(open("/usr/lib/tuxos/printer-drivers/catalog.json"))["drivers"])'
    findmnt -T /usr -n -o SOURCE,FSTYPE,OPTIONS >/run/qa-printer-base.before
    mkdir -m 755 "$qa_overlay"
    cmp "$qa_source/ui.py" /usr/lib/tuxos/printer-drivers/ui.py
    install -m 644 "$qa_source/driverctl.py" "$qa_source/ui.py" "$qa_overlay/"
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
    mkdir -p /run/systemd/system-generators /run/systemd/system
    qa_generator=/run/systemd/system-generators/tuxos-printer-drivers
    install -m 755 "$qa_source/generator" "$qa_generator"
    # /run can be mounted noexec. Scope the executable exception to this
    # one test-only generator, and keep nosuid/nodev/ro on that bind.
    mount --bind "$qa_generator" "$qa_generator"
    mount -o remount,bind,ro,nosuid,nodev,exec "$qa_generator"
    printer_qa_check_exec_bind "$qa_generator"
    test "$(stat -c '%u:%a' "$qa_generator")" = 0:755
    cmp "$qa_source/generator" "$qa_generator"
    rc=0
    "$qa_generator" || rc=$?
    test "$rc" -eq 1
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

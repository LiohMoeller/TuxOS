from pathlib import Path

guestpath=Path("work/guard-qa/kcm-guest.py")
guest=guestpath.read_text()
needle="    fast_switch(icon)\n"
assert guest.count(needle)==1
guest=guest.replace(needle,'''    # Isolated signed #212 fixture; mount only the rebuilt helper for this
    # diagnostic VM. Both existing accounts are disposable QA accounts.
    import hashlib
    patched=probe_dir/"plasmalogin-helper"
    shutil.copyfile(inbox/"plasmalogin-helper-patched",patched)
    patched.chmod(0o755)
    binary,=[Path(line) for line in subprocess.check_output(
        ["dpkg-query","-L","plasma-login-manager"],text=True).splitlines()
        if line.endswith("/plasmalogin-helper")]
    assert hashlib.sha256(binary.read_bytes()).digest()!=hashlib.sha256(patched.read_bytes()).digest()
    subprocess.run(["mount","--bind",str(patched),str(binary)],check=True)
    initial,_=wait_until(lambda:graphical("astronaut"),"initial admin session")
    subprocess.run(["loginctl","terminate-session",initial],check=True)
    wait_until(lambda:not process_ids("astronaut","plasmashell"),"admin logout")
    wait_home_inactive("astronaut")
    import re

    def journal_count(pattern):
        logs=subprocess.check_output(["journalctl","-b","-u","plasmalogin.service","--no-pager","-o","cat"],
                                     text=True)
        return len(re.findall(pattern,logs,re.I))

    wrong_pattern=r'Authentication for user\\s+["\\x27]?kcmtest["\\x27]?\\s+failed|pam_systemd_home\\(plasmalogin:auth\\): Failed to acquire home for user kcmtest'
    wrong_before=journal_count(wrong_pattern)
    print("QA_SWITCH_LOGIN_NORMAL_BAD",flush=True)
    wait_until(lambda:journal_count(wrong_pattern)>wrong_before,"native wrong password rejected",60)
    wait_until(lambda:active_session() and session_property(active_session(),"Class")=="greeter",
               "greeter remains after wrong password")
    assert not os.path.ismount("/home/kcmtest") and not process_ids("kcmtest","plasmashell")
    print("QA_GRAPHICAL_WRONG_PASSWORD_DENIED",flush=True)

    normal,shell=login_marker("NORMAL","kcmtest")
    inspect_desktop("kcmtest")
    wait_fresh_login_handoff("kcmtest")
    # Recreate the real ENOSPC condition: normal Btrfs home auto-grows
    # while the primary fixed ext4 image is sparse and inactive.
    free=os.statvfs("/home")
    primary=Path("/home/astronaut.home").stat()
    assert primary.st_size-primary.st_blocks*512>free.f_bavail*free.f_frsize
    switch_screen("kcmtest",normal)
    guard_pattern=r'Refusing graphical login: encrypted home unavailable'
    before=journal_count(guard_pattern)
    print("QA_SWITCH_LOGIN_ADMIN",flush=True)
    wait_until(lambda:journal_count(guard_pattern)>before,"native no-space guard",150)
    wait_until(lambda:active_session() and session_property(active_session(),"Class")=="greeter",
               "greeter remains after ENOSPC rejection")
    assert not os.path.ismount("/home/astronaut")
    assert not process_ids("astronaut","plasmashell")
    assert process_ids("kcmtest","plasmashell")==shell
    assert session_property(normal,"LockedHint")=="yes"
    print("QA_GRAPHICAL_ENOSPC_DENIED",flush=True)
    print("QA_GRAPHICAL_GUARD_COMPLETE",flush=True)
    while True:
        assert not os.path.ismount("/home/astronaut")
        assert not process_ids("astronaut","plasmashell")
        assert process_ids("kcmtest","plasmashell")==shell
        time.sleep(1)
''')
guestpath.write_text(guest)
hostpath=Path("tests/boot.py")
host=hostpath.read_text()
needle='switch_targets = (("NORMAL", "Cosmonaut", test_credentials[1]),'
assert host.count(needle)==1
host=host.replace(needle,'''switch_targets = (("NORMAL_BAD", "Cosmonaut", "definitelywrongqa"),
                                          ("NORMAL", "Cosmonaut", test_credentials[1]),''')
needle='                        if "QA_KCM_RUNTIME" in output:\n                            break\n'
assert host.count(needle)==1
host=host.replace(needle,'''                        if "QA_GRAPHICAL_GUARD_COMPLETE" in output:
                            assert "QA_GRAPHICAL_WRONG_PASSWORD_DENIED" in output
                            assert "QA_GRAPHICAL_ENOSPC_DENIED" in output
                            assert authorized
                            qmp("screendump",filename=str((out/"guard-rejected.ppm").absolute()))
                            for line in output.splitlines():
                                if line.startswith("QA_GRAPHICAL_"):
                                    print(line,flush=True)
                            sys.exit(0)
'''+needle)
# The genuine greeter keeps the rejected password selected rather than
# restoring its placeholder. Clear only this observed retry field, before
# the existing gate requires the visible empty Password control again.
needle='                            wake_deadline = time.monotonic() + 45\\n'
assert host.count(needle)==1
host=host.replace(needle,'''                            if label=="NORMAL" and "QA_GRAPHICAL_WRONG_PASSWORD_DENIED" in output:
                                retry=out/"switch-normal-retry-before-clear.ppm"
                                end=time.monotonic()+30
                                while time.monotonic()<end:
                                    qmp("screendump",filename=str(retry.absolute()))
                                    visible=subprocess.check_output(
                                        ["tesseract",str(retry),"stdout","--psm","11"],
                                        text=True,stderr=subprocess.DEVNULL).lower()
                                    if all(word in visible for word in ("cosmonaut","restart","shut down")):
                                        break
                                    press("shift")
                                    time.sleep(.5)
                                else:
                                    raise RuntimeError("Wrong-password retry did not render actual account")
                                # Wrong password remains selected; explicitly
                                # empty it without entering any credential.
                                qmp("send-key",keys=[{"type":"qcode","data":"ctrl"},{"type":"qcode","data":"a"}],**{"hold-time":60})
                                press("backspace")
                                time.sleep(.5)
'''+needle)
hostpath.write_text(host)

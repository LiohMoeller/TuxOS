# Run on the isolated workflow runner only, after verifying the original QA
# artifact. This patches only test harness files, never the signed /usr,
# signing keys, disk images, policies or public update configuration.
from pathlib import Path

guest_path = Path("work/avatar-qa/kcm-guest.py")
guest = guest_path.read_text()
assert guest.count("    fast_switch(icon)\n") == 1
guest = guest.replace("    fast_switch(icon)\n", """    # Stop the actual initial GUI session; both encrypted homes must lock.
    initial, _ = wait_until(lambda: graphical("astronaut"), "initial admin session")
    helper = probe_dir / "avatar-property-probe"
    shutil.copyfile(inbox / "avatar-property-probe", helper)
    helper.chmod(0o755)
    subprocess.run(["loginctl", "terminate-session", initial], check=True)
    wait_home_inactive("astronaut")
    wait_home_inactive("kcmtest")
    wait_until(lambda: active_session() and session_property(active_session(), "Class") == "greeter",
               "real greeter before avatar probe")
    assert icon == Path("/var/cache/systemd/home/astronaut/avatar")
    # The real uid, real system bus, real AccountsService and NSS, with both
    # encrypted homes unmounted. No new policy or credential is needed.
    subprocess.run(["runuser", "-u", "plasmalogin", "--", str(helper),
                    "astronaut", str(icon), "kcmtest"], check=True, timeout=15)
    assert not os.path.ismount("/home/astronaut")
    assert not os.path.ismount("/home/kcmtest")
    print("QA_AVATAR_VALIDATION_COMPLETE", flush=True)
    # The special host fixture exits after this exact native marker; never
    # continue the normal lifecycle or claim OTA/other qualification here.
    while True:
        time.sleep(10)
""")
guest_path.write_text(guest)

host_path = Path("tests/boot.py")
host = host_path.read_text()
needle = '                        if "QA_KCM_RUNTIME" in output:\n                            break\n'
assert host.count(needle) == 1
host = host.replace(needle, """                        if "QA_AVATAR_VALIDATION_COMPLETE" in output:
                            for line in output.splitlines():
                                if line.startswith("QA_AVATAR_"):
                                    print(line, flush=True)
                            assert "QA_AVATAR_NATIVE_ACCOUNTS_SERVICE_GREETER" in output
                            assert authorized, "No genuine KCM authentication observed"
                            sys.exit(0)
""" + needle)
host_path.write_text(host)

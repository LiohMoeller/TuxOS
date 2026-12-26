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
    from PyQt6.QtGui import QImage
    image = QImage(str(icon))
    pixel = image.pixelColor(image.width() // 2, image.height() // 2)
    assert (pixel.red(), pixel.green(), pixel.blue()) == (36, 230, 91), "real KCM did not save the visual fixture"

    # Both homes locked; stop only the disposable greeter. Bind an actual
    # Debian 6.7.4-3 greeter binary compiled from the proposed upstream patch
    # over its existing path for this volatile test, not over a user session,
    # not modifying /usr, signed media or any production release.
    import hashlib
    import pwd
    patched = probe_dir / "plasma-login-greeter"
    shutil.copyfile(inbox / "plasma-login-greeter-patched", patched)
    patched.chmod(0o755)
    binary, = [Path(line) for line in subprocess.check_output(
        ["dpkg-query", "-L", "plasma-login-manager"], text=True).splitlines()
        if line.endswith("/plasma-login-greeter")]
    assert binary.is_file()
    assert hashlib.sha256(binary.read_bytes()).digest() != hashlib.sha256(patched.read_bytes()).digest()
    subprocess.run(["systemctl", "stop", "plasmalogin.service"], check=True)
    wait_until(lambda: not process_ids("plasmalogin", "kwin_wayland"), "old greeter stopped")
    subprocess.run(["mount", "--bind", str(patched), str(binary)], check=True)
    subprocess.run(["systemctl", "start", "plasmalogin.service"], check=True)
    wait_until(lambda: active_session() and session_property(active_session(), "Class") == "greeter",
               "patched greeter active")
    patched_stat = patched.stat()
    greeter_uid = pwd.getpwnam("plasmalogin").pw_uid

    def patched_running():
        for pid in Path("/proc").iterdir():
            if not pid.name.isdigit():
                continue
            try:
                if pid.stat().st_uid != greeter_uid:
                    continue
                exe = (pid / "exe").stat()
                if (exe.st_dev, exe.st_ino) == (patched_stat.st_dev, patched_stat.st_ino):
                    return True
            except (FileNotFoundError, ProcessLookupError, PermissionError):
                pass
        return False

    wait_until(patched_running, "actual patched ELF as greeter uid")
    assert not os.path.ismount("/home/astronaut")
    assert not os.path.ismount("/home/kcmtest")
    print("QA_AVATAR_PATCHED_GREETER_EXEC", flush=True)
    print("QA_AVATAR_VISUAL_READY", flush=True)
    # The host verifies actual rendered pixels; keep the QA guest alive.
    while True:
        assert not os.path.ismount("/home/astronaut")
        assert not os.path.ismount("/home/kcmtest")
        time.sleep(1)
""")
guest_path.write_text(guest)

host_path = Path("tests/boot.py")
host = host_path.read_text()
import shutil
shutil.copyfile("../qa-avatar/greeter_ocr.py", "tests/greeter_ocr.py")
needle = '                        if "QA_KCM_RUNTIME" in output:\n                            break\n'
assert host.count(needle) == 1
host = host.replace(needle, """                        if "QA_AVATAR_VISUAL_READY" in output:
                            assert "QA_AVATAR_NATIVE_ACCOUNTS_SERVICE_GREETER" in output
                            assert "QA_AVATAR_PATCHED_GREETER_EXEC" in output
                            assert authorized, "No genuine KCM authentication observed"
                            screen = out / "avatar-patched.ppm"
                            from greeter_ocr import locate
                            deadline = time.monotonic() + 75
                            while time.monotonic() < deadline:
                                press("shift")
                                time.sleep(.5)
                                qmp("screendump",filename=str(screen.absolute()))
                                if all(locate(screen, name) for name in ("Astronaut", "Cosmonaut", "Password")):
                                    break
                            else:
                                raise RuntimeError("Patched actual greeter did not render both accounts")

                            def select_label(frame, name):
                                deadline=time.monotonic()+45
                                while time.monotonic() < deadline:
                                    press("shift")
                                    time.sleep(.5)
                                    qmp("screendump",filename=str(frame.absolute()))
                                    point=locate(frame,name)
                                    if point:
                                        x,y=point
                                        with Image.open(frame) as original:
                                            width,height=original.size
                                        qmp("input-send-event",events=[
                                            {"type":"abs","data":{"axis":"x","value":int(x*32767/width)}},
                                            {"type":"abs","data":{"axis":"y","value":int(y*32767/height)}}])
                                        time.sleep(.25)
                                        qmp("input-send-event",events=[{"type":"btn","data":{"button":"left","down":True}}])
                                        time.sleep(.14)
                                        qmp("input-send-event",events=[{"type":"btn","data":{"button":"left","down":False}}])
                                        return point
                                raise RuntimeError("Actual account label unavailable: "+name)

                            def green_fraction(name, frame):
                                # Select the actual OCR-located user label.
                                # The selected avatar's central region is
                                # approximately 12% of frame height above
                                # that label, verified with #209's native
                                # two-account screenshot. No screenshot
                                # modification or synthetic screen.
                                select_label(frame, name)
                                time.sleep(1)
                                x, y = select_label(frame, name)
                                time.sleep(1)
                                qmp("screendump", filename=str(frame.absolute()))
                                with Image.open(frame) as original:
                                    pic = original.convert("RGB")
                                    radius = int(pic.height * .04)
                                    center_y = y - pic.height * .12
                                    region = pic.crop((int(x-radius), int(center_y-radius),
                                                       int(x+radius), int(center_y+radius)))
                                    pixels = list(region.getdata())
                                    return sum(g > 170 and r < 100 and b < 140
                                               for r, g, b in pixels) / len(pixels)

                            selected = green_fraction("Astronaut", out / "avatar-astronaut.ppm")
                            other = green_fraction("Cosmonaut", out / "avatar-cosmonaut.ppm")
                            print("QA_AVATAR_VISUAL_GREEN_FRACTION", selected, other, flush=True)
                            if selected < .65 or other > .1:
                                raise RuntimeError("Actual greeter did not render the configured avatar on the correct account")
                            for line in output.splitlines():
                                if line.startswith("QA_AVATAR_"):
                                    print(line, flush=True)
                            print("QA_AVATAR_MODEL_VISUAL_VALIDATION_COMPLETE", flush=True)
                            sys.exit(0)
""" + needle)
host_path.write_text(host)

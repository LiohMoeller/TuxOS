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
# Real #211 and avatar #4 screenshots show Cosmonaut on a gold wallpaper
# blur; luminance OCR reads only "Cosmona". Blue-channel OCR at 2x reads
# both exact labels. Keep original frames and require exact unique words.
old = 'for scale,psm in ((2,"11"),(1,"11"),(2,"6")):\n                    prepared=ImageOps.autocontrast(original.resize('
new = 'for channel,scale,psm in ((original,2,"11"),(blue,2,"11"),(original,1,"11"),(original,2,"6")):\n                    prepared=ImageOps.autocontrast(channel.resize('
assert host.count(old) == 1
host = host.replace(old,new)
old = 'original=im.convert("L")\n                boxes=None'
new = 'original=im.convert("L")\n                    blue=im.convert("RGB").getchannel("B")\n                boxes=None'
assert host.count(old) == 1
host = host.replace(old,new)
needle = '                        if "QA_KCM_RUNTIME" in output:\n                            break\n'
assert host.count(needle) == 1
host = host.replace(needle, """                        if "QA_AVATAR_VISUAL_READY" in output:
                            assert "QA_AVATAR_NATIVE_ACCOUNTS_SERVICE_GREETER" in output
                            assert "QA_AVATAR_PATCHED_GREETER_EXEC" in output
                            assert authorized, "No genuine KCM authentication observed"
                            screen = out / "avatar-patched.ppm"
                            deadline = time.monotonic() + 40
                            while time.monotonic() < deadline:
                                qmp("screendump", filename=str(screen.absolute()))
                                rendered = subprocess.check_output(
                                    ["tesseract", str(screen), "stdout", "--psm", "11"],
                                    text=True, stderr=subprocess.DEVNULL).lower()
                                from PIL import ImageOps
                                import io
                                with Image.open(screen) as im:
                                    blue = im.convert("RGB").getchannel("B")
                                    blue = ImageOps.autocontrast(blue.resize(
                                        (blue.width*2,blue.height*2),Image.Resampling.LANCZOS))
                                    data=io.BytesIO()
                                    blue.save(data,format="PNG")
                                names=subprocess.check_output(
                                    ["tesseract","stdin","stdout","--psm","11"],
                                    input=data.getvalue(),stderr=subprocess.DEVNULL).decode().lower()
                                if "password" in rendered and all(word in names.split() for word in ("astronaut", "cosmonaut")):
                                    break
                                press("shift")
                                time.sleep(1)
                            else:
                                raise RuntimeError("Patched actual greeter did not render both accounts")

                            def green_fraction(name, frame):
                                # Select the actual OCR-located user label.
                                # The selected avatar's central region is
                                # approximately 12% of frame height above
                                # that label, verified with #209's native
                                # two-account screenshot. No screenshot
                                # modification or synthetic screen.
                                click_label(frame, name, timeout=20, case_sensitive=True)
                                time.sleep(1)
                                x, y = click_label(frame, name, timeout=20, case_sensitive=True)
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

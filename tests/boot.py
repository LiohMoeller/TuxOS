"""Boot an ephemeral VM. All writable guest disks are created here."""
import pathlib, tempfile, time, subprocess, socket, json, sys, os
from pathlib import Path
import secrets, string, re
from ipp_evidence import wait_for_print_document

def restore_tree_visible(frame, anchor):
    """Read parent, child and Restore from the real frame, not synthetic UI."""
    from PIL import Image, ImageOps
    import io
    required = ("documents", "welcome.txt", "restore")
    def contains(raw):
        return all(word in raw.lower() for word in required)
    full = subprocess.check_output(["tesseract", str(frame), "stdout", "--psm", "11"],
                                   text=True, stderr=subprocess.DEVNULL)
    if contains(full):
        return True
    # Sparse full-screen OCR can skip the highlighted Documents row. Read
    # the real restore pane around the previously located folder text,
    # enlarging and inverting only the OCR input; retain original evidence.
    x, y = anchor
    with Image.open(frame) as im:
        w, h = im.size
        bounds = (max(0, int(x-w*.13)), max(0, int(y-h*.20)),
                  min(w, int(x+w*.40)), min(h, int(y+h*.27)))
        area = im.convert("L").crop(bounds)
        area = ImageOps.invert(area.resize((area.width*2, area.height*2),
                                         Image.Resampling.LANCZOS))
        data = io.BytesIO()
        area.save(data, format="PNG")
    for psm in ("11", "6"):
        text = subprocess.check_output(["tesseract", "stdin", "stdout", "--psm", psm],
                                       input=data.getvalue(), stderr=subprocess.DEVNULL).decode()
        if contains(text):
            return True
    return False

out = Path(os.environ.get("TUXOS_EVIDENCE", "evidence"))
out.mkdir(parents=True, exist_ok=True)
clean_smoke = os.environ.get("TUXOS_SMOKE_CLEAN") == "1"
welcome_only = os.environ.get("TUXOS_WELCOME_ONLY") == "1"
wifi_native = os.environ.get("TUXOS_WIFI_NATIVE") == "1"
if wifi_native and (clean_smoke or welcome_only):
    raise ValueError("Wi-Fi QA requires a disposable installed VM")
secure_boot = os.environ.get("TUXOS_SECURE_BOOT") == "1"
enable_after_install = os.environ.get("TUXOS_SECURE_AFTER_INSTALL") == "1"
reject_untrusted = os.environ.get("TUXOS_SECURE_REJECT") == "1"
if reject_untrusted and not (secure_boot and clean_smoke):
    raise ValueError("Rejection test requires Secure Boot and the isolated rejection fixture")
iso, = Path("dist" if clean_smoke else "work/qa").glob("*.iso")
with tempfile.TemporaryDirectory() as tmp:
    disk = Path(tmp, "target.raw")
    disk.touch()
    disk.open("rb+").truncate(64 * 1024**3)
    mon = tmp + "/qmp"
    serial = out/"serial.txt"
    serial.touch()
    disk_bus = os.environ.get("TUXOS_QEMU_DISK", "virtio")
    drive = ["-drive", f"file={disk},format=raw,if=none,id=ssd"]
    if disk_bus == "usb":
        # Two equally large writable candidates. The guest must explicitly pick
        # the USB disk and never write to the internal disk, even temporarily.
        # Pre-existing filesystem on the disposable USB target for the live user's UDisks test.
        subprocess.run(["mkfs.ext4", "-q", "-F", "-L", "TUXOSUSB", "-b", "4096",
                        str(disk), "16384"], check=True)
        guard = Path(tmp, "internal.raw")
        with guard.open("xb") as f:
            f.truncate(disk.stat().st_size)
        # Simulate an existing internal TuxOS root with a conflicting label.
        subprocess.run(["sfdisk", str(guard)], input="label: gpt\nstart=2048,size=131072,name=TUXOS_ROOT\n",
                       text=True, check=True)
        subprocess.run(["mkfs.ext4", "-q", "-F", "-L", "TUXOS_ROOT", "-b", "4096",
                        "-E", "offset=1048576", str(guard), "16384"], check=True)
        guard_mtime = guard.stat().st_mtime_ns
        usb_device = "usb-storage,drive=ssd,bus=xhci.0,serial=TUXOSTEST,removable=off"
        target_device = [
            "-drive", f"file={guard},format=raw,if=none,id=internal",
            "-device", "virtio-blk-pci,drive=internal,serial=TUXOSGUARD",
            "-device", "qemu-xhci,id=xhci", "-device", usb_device + ",port=1"]
    elif disk_bus == "virtio":
        target_device = ["-device", "virtio-blk-pci,drive=ssd,serial=TUXOSTEST"]
    elif disk_bus == "sata":
        # ICH9 AHCI matches the SATA controller exposed by common VirtualBox VMs.
        target_device = ["-device", "ich9-ahci,id=ahci", "-device",
                         "ide-hd,drive=ssd,bus=ahci.0,serial=TUXOSTEST"]
    elif disk_bus == "nvme":
        target_device = ["-device", "nvme,drive=ssd,serial=TUXOSTEST"]
    else:
        raise ValueError("Unsupported TUXOS_QEMU_DISK: " + disk_bus)
    usb_smoke = clean_smoke and os.environ.get("TUXOS_SMOKE_USB") == "1"
    live_device = (["-device", "qemu-xhci,id=live-xhci",
                    "-drive", f"file={iso},format=raw,if=none,id=liveusb,readonly=on",
                    "-device", "usb-storage,drive=liveusb,bus=live-xhci.0,bootindex=1"]
                   if usb_smoke else ["-cdrom", str(iso), "-boot", "once=d"])
    command = ["qemu-system-x86_64","-machine","q35,accel=kvm","-cpu","host",
        "-smbios","type=1,manufacturer=QEMU,product=TUXOS-CI","-m","6144","-smp","2","-display","none","-vga","virtio","-drive","if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd","-drive","if=pflash,format=raw,snapshot=on,file=/usr/share/OVMF/OVMF_VARS_4M.fd",
        "-nic","user,model=virtio-net-pci","-device","virtio-tablet-pci",*drive,*target_device,
        *live_device,"-serial","file:"+str(out/"kernel.txt"),"-serial","file:"+str(serial),"-qmp",f"unix:{mon},server=on,wait=off"]
    if wifi_native:
        command[command.index("type=1,manufacturer=QEMU,product=TUXOS-CI")] += ",serial=TUXOS-WIFI-QA"
    def use_secure_firmware():
        import shutil
        varstore = Path(tmp, "vars.fd")
        shutil.copyfile("/usr/share/OVMF/OVMF_VARS_4M.ms.fd", varstore)
        if reject_untrusted:
            command[command.index("-cdrom"):command.index("-serial")] = [
                "-drive","file=work/qa/untrusted.img,format=raw,if=none,id=bad,snapshot=on",
                "-device","virtio-blk-pci,drive=bad,bootindex=1"]
        command[command.index("q35,accel=kvm")] = "q35,accel=kvm,smm=on"
        command[command.index("if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd")] = "if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.secboot.fd"
        command[command.index("if=pflash,format=raw,snapshot=on,file=/usr/share/OVMF/OVMF_VARS_4M.fd")] = f"if=pflash,format=raw,file={varstore}"
        command.extend(["-global", "driver=cfi.pflash01,property=secure,value=on"])
    if secure_boot:
        use_secure_firmware()
    proc = subprocess.Popen(command)
    try:
        for _ in range(40):
            if Path(mon).exists(): break
            time.sleep(.25)
        sock = socket.socket(socket.AF_UNIX)
        sock.settimeout(15)
        sock.connect(mon)
        stream = sock.makefile("rwb", buffering=0)
        assert "QMP" in json.loads(stream.readline())
        def qmp(cmd, **args):
            stream.write(json.dumps({"execute":cmd,"arguments":args}).encode()+b"\n")
            while True:
                msg = json.loads(stream.readline())
                if "return" in msg: return msg["return"]
                if "error" in msg: raise RuntimeError(msg)
        def check_guard(phase):
            stats, = [d["stats"] for d in qmp("query-blockstats") if d.get("device") == "internal"]
            if (stats["wr_operations"] or stats.get("unmap_operations", 0)
                    or guard.stat().st_mtime_ns != guard_mtime):
                raise RuntimeError("Internal disk modified during " + phase)
            print("QA_INTERNAL_UNCHANGED", phase, flush=True)

        qmp("qmp_capabilities")
        if reject_untrusted:
            # A timeout alone is not evidence. Require shim's explicit
            # verification failure, and never accept a booted guest.
            screenshot = out/"untrusted.ppm"
            for n in range(30):
                if proc.poll() is not None:
                    raise RuntimeError("VM exited before verifying rejection")
                if "QA_LIVE_BOOT" in serial.read_text(errors="replace"):
                    raise RuntimeError("Untrusted EFI binary was accepted")
                qmp("screendump", filename=str(screenshot.absolute()))
                message = subprocess.check_output(
                    ["tesseract", str(screenshot), "stdout"], text=True,
                    stderr=subprocess.DEVNULL).lower()
                if "security violation" in message or "verification failed" in message:
                    (out/"rejection.txt").write_text(message)
                    print("Secure Boot rejected the unsigned bootloader")
                    sys.exit(0)
                time.sleep(2)
            raise RuntimeError("No explicit Secure Boot rejection observed")
        for n in range(150):
            if proc.poll() is not None: raise RuntimeError("VM exited")
            if "QA_FAIL" in serial.read_text(errors="replace"): raise RuntimeError("Guest failed")
            if "Start PXE" in (out/"kernel.txt").read_text(errors="replace"):
                qmp("screendump",filename=str((out/"firmware.ppm").absolute()))
                raise RuntimeError("UEFI fell through to PXE")
            if n==110 and "QA_LIVE_BOOT" not in serial.read_text(errors="replace"):
                qmp("screendump",filename=str((out/"early-error.ppm").absolute()))
                raise RuntimeError("No live service")
            if n in (15,55,120,149):
                qmp("screendump",filename=str((out/f"boot-{n}.ppm").absolute()))
            if "TUXOS_PLASMA_READY" in serial.read_text(errors="replace"):
                qmp("screendump",filename=str((out/"live.ppm").absolute()))
                break
            time.sleep(1)
        else: raise TimeoutError("Plasma readiness probe failed")
        if "QA_LIVE_LDCONFIG_CACHE_READY" not in serial.read_text(errors="replace"):
            raise RuntimeError("Verified live loader cache not used")
        if secure_boot and "QA_SECURE_BOOT_ACTIVE" not in serial.read_text(errors="replace"):
            raise RuntimeError("Secure Boot validation not active in the live guest")
        if clean_smoke:
            if usb_smoke and "QA_LIVE_MEDIUM_PROTECTED" not in serial.read_text(errors="replace"):
                raise RuntimeError("Live USB missing desktop protection")
            assert "QA_WIZARD" not in serial.read_text(errors="replace")
            print("Clean public ISO reached the Plasma live desktop via", "USB" if usb_smoke else "optical media")
            sys.exit(0)
        def press(key):
            qmp("send-key",keys=[{"type":"qcode","data":key}],**{"hold-time":60})
            time.sleep(.14)
        def click_label(frame, label, timeout=30, case_sensitive=False, require_enabled=False, wake_greeter=False, upper_fraction=None):
            import csv, io
            from PIL import Image, ImageOps
            wanted = label.split() if case_sensitive else label.lower().split()
            for _ in range(timeout):
                if wake_greeter:
                    press("shift")
                    time.sleep(.35)
                qmp("screendump",filename=str(frame.absolute()))
                # Different text sizes and Breeze button borders need both
                # sparse and block OCR. In particular sparse OCR at scale 2
                # drops "files" from the genuine Restore files button.
                # Always match unique complete rendered text, never guess
                # screen coordinates or change the unaltered evidence.
                with Image.open(frame) as im:
                    width,height=im.size
                    original=im.convert("L")
                    blue=im.convert("RGB").getchannel("B")
                boxes=None
                # The gold Saturn blur obscures the unselected account in
                # luminance OCR (Cosmonaut becomes Cosmona). The unchanged
                # blue channel retains contrast on both real account labels.
                scans=[(original,2,"11"),(original,1,"11"),(original,2,"6")]
                if wake_greeter:
                    scans.insert(1,(blue,2,"11"))
                    # Actual single-account greeter Password is missed by
                    # sparse PSM11 but read correctly by PSM12.
                    scans.append((original,1,"12"))
                for channel,scale,psm in scans:
                    prepared=ImageOps.autocontrast(channel.resize(
                        (scale*width,scale*height),Image.Resampling.LANCZOS))
                    data=io.BytesIO()
                    prepared.save(data,format="PNG")
                    raw=subprocess.check_output(["tesseract","stdin","stdout","--psm",psm,"tsv"],
                                               input=data.getvalue(),stderr=subprocess.DEVNULL).decode()
                    lines={}
                    for word in csv.DictReader(io.StringIO(raw),delimiter="\t"):
                        if word["text"].strip():
                            key=tuple(word[k] for k in ("page_num","block_num","par_num","line_num"))
                            lines.setdefault(key,[]).append(word)
                    matches=[]
                    for line in lines.values():
                        words=[w["text"] if case_sensitive else w["text"].lower() for w in line]
                        for i in range(len(words)-len(wanted)+1):
                            if words[i:i+len(wanted)]==wanted:
                                match=line[i:i+len(wanted)]
                                if upper_fraction is None or max(int(w["top"])/scale for w in match)<height*upper_fraction:
                                    matches.append(match)
                    if len(matches)==1:
                        boxes=matches[0]
                        break
                if boxes:
                    left = min(int(w["left"]) for w in boxes)/scale
                    right = max(int(w["left"])+int(w["width"]) for w in boxes)/scale
                    top = min(int(w["top"]) for w in boxes)/scale
                    bottom = max(int(w["top"])+int(w["height"]) for w in boxes)/scale
                    # The default dark theme dims disabled folder text while
                    # snapshot metadata is loading. Native OCR can still read
                    # it, but do not click until the actual text is enabled.
                    if require_enabled and original.crop((int(left),int(top),int(right+1),int(bottom+1))).getextrema()[1] < 150:
                        time.sleep(.5)
                        continue
                    x=(left+right)/2
                    y=(top+bottom)/2
                    qmp("input-send-event",events=[
                        {"type":"abs","data":{"axis":"x","value":int(x*32767/width)}},
                        {"type":"abs","data":{"axis":"y","value":int(y*32767/height)}}])
                    time.sleep(.25)
                    qmp("input-send-event",events=[{"type":"btn","data":{"button":"left","down":True}}])
                    time.sleep(.14)
                    qmp("input-send-event",events=[{"type":"btn","data":{"button":"left","down":False}}])
                    return x, y
                time.sleep(.5)
            raise RuntimeError("Could not locate native UI button "+label)

        def wait_for(marker, timeout=60, occurrence=1):
            for _ in range(timeout):
                output=serial.read_text(errors="replace")
                if output.count("QA_"+marker) >= occurrence: return
                if any(msg in output for msg in ("QA_FAIL","QA_INPUT_ERROR","QA_NAV_ERROR","QA_DISK_ERROR")): break
                time.sleep(1)
            qmp("screendump",filename=str((out/"error.ppm").absolute()))
            observed = [line.strip() for line in output.splitlines() if line.startswith("QA_")]
            raise RuntimeError("Did not reach "+marker+"; latest QA markers: "+", ".join(observed[-10:]))
        def close_native():
            qmp("send-key",keys=[{"type":"qcode","data":"alt"},{"type":"qcode","data":"f4"}],**{"hold-time":60})

        def native_text(frame):
            qmp("screendump",filename=str(frame.absolute()))
            return " ".join(subprocess.check_output(["tesseract",str(frame),"stdout","--psm","11"],
                                            text=True,stderr=subprocess.DEVNULL).lower().split())

        def wait_update_state(state,frame,timeout=120):
            deadline=time.monotonic()+timeout
            stable=0
            while time.monotonic()<deadline:
                visible=native_text(frame)
                restart="restart now" in visible
                if state=="INSTALLED":
                    match=restart and "update installed" in visible
                elif state=="CURRENT":
                    match="system is up to date" in visible and not restart
                elif state=="ACQUIRED":
                    match=("available version" in visible and not restart and
                           "update downloaded and verified" in visible and "install update" in visible)
                elif state in ("AVAILABLE","DIRTY"):
                    match=("available version" in visible and not restart and
                           "download and install" in visible and "update downloaded and verified" not in visible)
                else:
                    raise ValueError("Unknown native update state: "+state)
                stable=stable+1 if match else 0
                if stable>=2:
                    return
                time.sleep(1)
            raise RuntimeError("Unexpected actual Tuxupdate restart state: "+state)

        def verify_update_state(state):
            wait_for("TUXUPDATE_STATE_"+state,300 if state=="DIRTY" else 120)
            frame=out/("tuxupdate-native-"+state.lower()+".ppm")
            wait_update_state(state,frame)
            print("QA_TUXUPDATE_NATIVE_"+state,flush=True)
            if state in ("ACQUIRED","DIRTY"):
                # v263 updatectl update starts with Acquire, which returns
                # EALREADY for an already acquired version; it never calls
                # Install in that case. Use the real unprivileged Tuxupdate
                # Install action, including its visible confirmation dialog.
                click_label(out/"tuxupdate-native-install-click.ppm",
                            "Download and install" if state=="DIRTY" else "Install update", require_enabled=True)
                confirm=out/"tuxupdate-native-install-confirm.ppm"
                deadline=time.monotonic()+40
                while time.monotonic()<deadline:
                    visible=native_text(confirm)
                    if "install system update" in visible and "personal files" in visible:
                        break
                    time.sleep(1)
                else:
                    raise RuntimeError("Native Tuxupdate install confirmation did not appear")
                click_label(confirm,"OK",require_enabled=True)
                wait_update_state("INSTALLED",out/"tuxupdate-native-install-transition.ppm",
                                  timeout=600 if state=="DIRTY" else 120)
                print("QA_TUXUPDATE_NATIVE_INSTALL_TRANSITION",flush=True)
            close_native()

        def wait_printer_page(frame, expected):
            # CUPS auth, if needed, must select the actual administrator. Do
            # not send a credential into an unreadable/locked-root prompt.
            deadline=time.monotonic()+90
            authorized=False
            stable=0
            while time.monotonic()<deadline:
                visible=native_text(frame)
                prompt=("password" in visible and ("username" in visible or "user name" in visible)
                        and ("complete the task" in visible or "authentication" in visible))
                if prompt:
                    stable=0
                    if "root" in visible or "wrong username" in visible:
                        raise RuntimeError("CUPS offered root or rejected administrator authentication")
                    if "astronaut" in visible and not authorized:
                        for key in password: press(key)
                        press("ret")
                        authorized=True
                elif expected in visible:
                    stable+=1
                    if stable>=2:
                        return authorized
                else:
                    stable=0
                time.sleep(1)
            raise RuntimeError("Native authorized printer page did not render: "+expected)

        if wifi_native:
            wait_for("WIFI_ACTIVE_PERSISTED",180)
        wait_for("WIZARD")
        qmp("screendump",filename=str((out/"welcome.ppm").absolute()))
        if welcome_only:
            # Start in English; choose German through the actual welcome controls.
            for index in (2,3,4,5,6,7,0):
                press("f9")
                wait_for("LANG"+str(index),12)
            qmp("screendump",filename=str((out/"welcome-de.ppm").absolute()))
            press("f6")
            wait_for("KEYBOARD")
            press("y")
            press("f10")
            wait_for("KEYMAP_OK")
            qmp("screendump",filename=str((out/"language-keyboard-de.ppm").absolute()))
            press("f6")
            wait_for("LANGUAGE_CONFIRM")
            qmp("screendump",filename=str((out/"language-confirmation.ppm").absolute()))
            # Cancel must leave the current chooser open; only confirmation may switch the session.
            press("f7")
            wait_for("LANGUAGE_CANCEL")
            press("f6")
            wait_for("LANGUAGE_CONFIRM", occurrence=2)
            start=time.monotonic()
            press("f8")
            qmp("screendump",filename=str((out/"applying-language.ppm").absolute()))
            wait_for("SWITCHING")
            wait_for("LOCALE_OK",90)
            print("Live Plasma language switch took",round(time.monotonic()-start,1),"seconds",flush=True)
            qmp("screendump",filename=str((out/"choice-de.ppm").absolute()))
            press("f11")
            wait_for("TRY_OK",20)
            qmp("screendump",filename=str((out/"try-desktop-de.ppm").absolute()))
            print("German keyboard, automatic localized relogin, resumed choices and Try verified",flush=True)
            sys.exit(0)
        for index,code in [(2,"fr"),(3,"it"),(4,"es"),(5,"nl"),(6,"pt-BR"),(7,"ja"),(0,"de"),(1,"en")]:
            press("f9")
            wait_for("LANG"+str(index),12)
            qmp("screendump",filename=str((out/f"installer-{code}.ppm").absolute()))
        for marker, frame in (("KEYBOARD","keyboard"), ("CHOICE","choice"), ("REGION","region"), ("DRIVE","drive"), ("ACCOUNT","account")):
            press("f6")
            wait_for(marker)
            qmp("screendump",filename=str((out/f"{frame}.ppm").absolute()))
        password="".join(secrets.choice(string.ascii_lowercase+string.digits) for _ in range(24))
        if disk_bus == "usb":
            # Exercise the lower limit through installation, LUKS login and rollback.
            rng = secrets.SystemRandom()
            password = "".join(c for pair in zip(rng.sample(string.ascii_lowercase, 4),
                                                  rng.sample(string.digits, 4)) for c in pair)
        for key in password: press(key)
        press("f7")
        wait_for("CONFIRM")
        qmp("screendump",filename=str((out/"review.ppm").absolute()))
        if wifi_native:
            click_label(out/"wifi-opt-in.ppm","Keep current Wi-Fi")
            qmp("screendump",filename=str((out/"wifi-review.ppm").absolute()))
        press("f8")
        wait_for("CONSOLE")
        qmp("screendump",filename=str((out/"confirmation.ppm").absolute()))
        # Click the destructive button on the independent graphical VT.
        # The bottom row has equal-width cancel and install buttons.
        from PIL import Image
        # The trusted display must actually show drive model, size and data
        # loss before injecting a genuine pointer click. A marker alone
        # cannot distinguish a rendered confirmation from a blank screen.
        rendered = subprocess.check_output(
            ["tesseract", str(out/"confirmation.ppm"), "stdout"], text=True,
            stderr=subprocess.DEVNULL).lower()
        # Tesseract consistently reads the uppercase I in VirtIO as a
        # lowercase l and the hexadecimal vendor ID 0x1af4 as Oxlaf4.
        # Allow only these OCR confusables, and require the exact device path
        # and vendor metadata on the same rendered confirmation.
        # The NVMe screenshot also reads the first numeric zero as O.
        expected_path = {"usb": r"/dev/sda", "sata": r"/dev/sda",
                         "nvme": r"/dev/nvme[0o]n1", "virtio": r"/dev/vda"}[disk_bus]
        expected_identity = (r"\bvirt[il]o\s+[0o]x[1il]af4\b" if disk_bus == "virtio"
                             else r"\bqemu\b")
        if (not re.search(expected_identity, rendered)
                or not re.search(expected_path + r"\s+64\.0 gib", rendered)
                or not re.search(r"all data on drive " + expected_path + r" will be erased", rendered)
                or "cancel" not in rendered):
            raise RuntimeError("Independent graphical drive confirmation not visible")
        if wifi_native and "unencrypted system partition" not in " ".join(rendered.split()):
            raise RuntimeError("Trusted Wi-Fi consent disclosure was not rendered")
        with Image.open(out/"confirmation.ppm") as frame:
            width, height = frame.size
        qmp("input-send-event", events=[
            {"type":"abs","data":{"axis":"x","value":int(32767*0.75)}},
            {"type":"abs","data":{"axis":"y","value":int(32767*(height-48)/height)}}])
        time.sleep(.25)
        qmp("input-send-event", events=[{"type":"btn","data":{"button":"left","down":True}}])
        time.sleep(.14)
        qmp("input-send-event", events=[{"type":"btn","data":{"button":"left","down":False}}])
        wait_for("STEP",120,occurrence=2)
        qmp("screendump",filename=str((out/"installation.ppm").absolute()))
        wait_for("INSTALLED",600)
        qmp("screendump",filename=str((out/"complete.ppm").absolute()))
        # Keep verifiable screenshots of every step for the design review.
        for frame in ("welcome", "keyboard", "choice", "region", "drive", "account", "review", "installation", "complete"):
            screenshot = out/(frame+".ppm")
            if not screenshot.is_file() or screenshot.stat().st_size < 1024:
                raise RuntimeError("Missing wizard screenshot: "+frame)
        # INSTALLED is emitted only after sync and successful unmounts.
        # End this VM and start a separate OVMF process with no CD drive.
        if disk_bus == "usb":
            wait_for("USB_INSTALL_ORDER_OK", 15)
            check_guard("installation")
        qmp("quit")
        proc.wait(30)
        stream.close()
        sock.close()
        Path(mon).unlink(missing_ok=True)
        command[command.index("-cdrom"):command.index("-serial")]=[]
        if disk_bus == "usb":
            # A new OVMF snapshot, a different machine ID and another USB
            # port. No boot entry or bootindex points at the installed ESP.
            # Secure OVMF uses a writable VARS file, unlike snapshot=on above.
            # Give the second computer its own pristine factory keys and NVRAM.
            # Reuse that store across *all* its subsequent updates/reboots.
            if secure_boot:
                import shutil
                shutil.copyfile("/usr/share/OVMF/OVMF_VARS_4M.ms.fd", Path(tmp, "vars.fd"))
            command[command.index(usb_device + ",port=1")] = usb_device + ",port=2"
            command.extend(["-uuid", "59e6f015-0026-4ef9-96a6-088a8f2dc224"])
        # Ordinary extra USB data is attached only after install, so the
        # installer target count/selection remains unchanged.
        data_usb=Path(tmp,"data-usb.raw")
        data_usb.touch()
        data_usb.open("rb+").truncate(64*1024**2)
        subprocess.run(["mkfs.ext4","-q","-F","-L","QAUSB",str(data_usb)],check=True)
        command.extend(["-device","qemu-xhci,id=qa-data-xhci",
                        "-drive",f"file={data_usb},format=raw,if=none,id=qadata",
                        "-device","usb-storage,drive=qadata,bus=qa-data-xhci.0,serial=TUXOSQADATA,removable=on"])
        command.extend(["-drive","file=work/test-update.raw,format=raw,if=none,readonly=on,id=update",
                        "-device","virtio-blk-pci,drive=update,serial=TUXOSUPDATE"])
        (out/"kernel.txt").rename(out/"live-kernel.txt")
        serial=out/"installed.txt"
        command[command.index("-serial")+3]="file:"+str(serial)
        if enable_after_install:
            assert not secure_boot and "QA_SECURE_BOOT_ACTIVE" not in (out/"serial.txt").read_text(errors="replace")
            use_secure_firmware()
            secure_boot = True
        peripheral_native = os.environ.get("TUXOS_PERIPHERAL_NATIVE") == "1"
        if peripheral_native:
            # Keep the two actual IPP prints on independent disposable
            # printers: the first can still be processing after its document
            # arrives, and ippeveprinter rejects another Create-Job as busy.
            # No production packages or network settings are added to the ISO.
            printer_spool=Path(tmp,"qa-print-spool")
            scoped_printer_spool=Path(tmp,"qa-scoped-print-spool")
            lifecycle_spools={
                "AUTO_RESTART":Path(tmp,"qa-print-auto-restart"),
                "FAULT_missing":Path(tmp,"qa-print-fault-missing"),
                "FAULT_partial":Path(tmp,"qa-print-fault-partial"),
                "FAULT_failure":Path(tmp,"qa-print-fault-failure"),
                "FAULT_timeout":Path(tmp,"qa-print-fault-timeout"),
                "FAULT_RECOVERY":Path(tmp,"qa-print-fault-recovery"),
            }
            printer_servers=[]
            endpoints=[
                (8631, printer_spool, "qa-ipp-server.txt", "TuxOS QA Printer"),
                (8632, scoped_printer_spool, "qa-ipp-scoped-server.txt", "TuxOS QA Scoped Printer"),
            ]
            endpoints.extend((port,spool,f"qa-ipp-{key.lower()}.txt",f"TuxOS QA {key}") for port,(key,spool) in enumerate(lifecycle_spools.items(),8633))
            for port, spool, log_name, name in endpoints:
                spool.mkdir(mode=0o700)
                assert not any(spool.iterdir())
                printer_log=(out/log_name).open("wb")
                printer_proc=subprocess.Popen(
                    ["ippeveprinter","-r","off","-n","localhost","-p",str(port),"-k","-d",str(spool),
                     "-f","application/pdf,image/pwg-raster,image/urf",name],
                    stdout=printer_log,stderr=subprocess.STDOUT)
                printer_servers.append((printer_proc,printer_log))
                for _ in range(50):
                    if printer_proc.poll() is not None:
                        raise RuntimeError("Disposable IPP printer could not start on port " + str(port))
                    try:
                        with socket.create_connection(("127.0.0.1",port),timeout=1):
                            break
                    except OSError:
                        time.sleep(.2)
                else:
                    raise RuntimeError("Disposable IPP printer is not listening on port " + str(port))
            # Emulated stereo HDA hardware and a private PCM capture implement
            # a genuine audio endpoint with no host sound server dependency.
            # Capture stays in the disposable temporary directory.
            audio_capture = Path(tmp, "qa-speakers.wav")
            command.extend(["-audiodev",f"wav,id=qa-audio,path={audio_capture},out.frequency=48000,out.channels=2,out.format=s16",
                            "-device","ich9-intel-hda","-device","hda-output,audiodev=qa-audio"])
        dirty_slot_native = os.environ.get("TUXOS_DIRTY_SLOT_NATIVE") == "1"
        if dirty_slot_native and (not secure_boot or disk_bus != "virtio" or peripheral_native):
            raise RuntimeError("Dirty-slot fixture requires its own disposable Secure Boot virtio VM")
        kcm_runtime = secure_boot and disk_bus == "virtio" and not peripheral_native and not dirty_slot_native
        kcm_socket = str(Path(tmp, "kcm-qa"))
        if kcm_runtime:
            # A private, disposable test-only input channel; not in the public ISO.
            command.extend(["-chardev", f"socket,id=kcmqa,path={kcm_socket},server=on,wait=off",
                            "-device", "virtio-serial-pci",
                            "-device", "virtserialport,chardev=kcmqa,name=org.tuxos.kcm-qa"])
        proc=subprocess.Popen(command)
        for _ in range(40):
            if Path(mon).exists(): break
            time.sleep(.25)
        sock=socket.socket(socket.AF_UNIX)
        sock.settimeout(15)
        sock.connect(mon)
        stream=sock.makefile("rwb",buffering=0)
        assert "QMP" in json.loads(stream.readline())
        qmp("qmp_capabilities")
        # Keep the private host endpoint connected before the guest opens
        # its virtio port; a disconnected port returns EOF immediately.
        # Do not send any credential until the guest reports readiness.
        kcm_channel = None
        if kcm_runtime:
            kcm_channel = socket.socket(socket.AF_UNIX)
            kcm_channel.settimeout(15)
            kcm_channel.connect(kcm_socket)
        results = ["STAGED", "EFI_STAGED", "UPDATED", "ROLLED_BACK"]
        if secure_boot:
            results.append("AUTO_FALLBACK")
        for attempt, result in enumerate(results, 1):
            wait_for("GREETER",360 if result == "AUTO_FALLBACK" else 180,attempt)
            if wifi_native and attempt == 1:
                wait_for("WIFI_INSTALLED_RECONNECTED",30)
            if secure_boot:
                wait_for("SECURE_BOOT_ACTIVE",30,attempt)
            # KWin's process can exist long before the login screen renders.
            # Wait for the actual account and greeter controls, not a fixed
            # sleep or an arbitrary nonblack frame. Shift wakes the greeter
            # without entering any credential. Keep the real PAM login gate.
            screen = out/f"greeter-{attempt}.ppm"
            deadline = time.monotonic() + 75
            stable = 0
            while time.monotonic() < deadline:
                if "QA_FAIL" in serial.read_text(errors="replace"):
                    raise RuntimeError("Guest failed before greeter rendered")
                qmp("screendump", filename=str(screen.absolute()))
                rendered = subprocess.check_output(
                    ["tesseract", str(screen), "stdout", "--psm", "11"],
                    text=True, stderr=subprocess.DEVNULL).lower()
                if all(word in rendered for word in
                       ("astronaut", "restart", "shut down", "desktop session")):
                    stable += 1
                    if stable == 2:
                        break
                else:
                    stable = 0
                    press("shift")
                time.sleep(1)
            else:
                raise RuntimeError("Installed greeter did not render its account and controls")
            print("QA_GREETER_RENDERED", attempt, flush=True)
            for key in password: press(key)
            time.sleep(1)
            press("ret")
            wait_for("UNLOCKED",160,attempt)
            qmp("screendump",filename=str((out/f"installed-{attempt}.ppm").absolute()))
            if attempt == 1:
                wait_for("BACKUP_OFFER",120)
                # Native popup can take focus only after its first click.
                # Retry only if the same real Later button is still visible;
                # stop immediately when the guest confirms it was dismissed.
                for _ in range(3):
                    click_label(out/"backup-first-login.ppm","Later",timeout=15,case_sensitive=True)
                    for _ in range(10):
                        if "QA_BACKUP_LATER" in serial.read_text(errors="replace"):
                            break
                        time.sleep(1)
                    if "QA_BACKUP_LATER" in serial.read_text(errors="replace"):
                        break
                wait_for("BACKUP_LATER",45)
            wait_for("DEVICE_PLACES_READY",90,attempt)
            frame=out/f"dolphin-places-{attempt}.ppm"
            # The actual Places label must be read from the native UI.
            # The default 760x560 Dolphin window scrolls the narrow Places
            # panel; #214 showed genuine USB data below its initial viewport.
            # Maximize using Plasma's real shortcut, then scroll the Places
            # pane, preserving unaltered screenshots for review.
            # #215 proved shortcut was not applied and the pointer scrolled
            # wallpaper. Locate the actual title and double-click it, then
            # locate a genuine sidebar item so the pointer is inside Places
            # irrespective of window geometry or maximize state.
            click_label(out/f"dolphin-title-{attempt}.ppm","Dolphin",timeout=20,case_sensitive=True)
            qmp("input-send-event",events=[{"type":"btn","data":{"button":"left","down":True}}])
            time.sleep(.10)
            qmp("input-send-event",events=[{"type":"btn","data":{"button":"left","down":False}}])
            time.sleep(1)
            click_label(out/f"dolphin-overview-{attempt}.ppm","Recent Files",timeout=20,case_sensitive=True)
            for _ in range(5):
                qmp("input-send-event",events=[{"type":"btn","data":{"button":"wheel-down","down":True}}])
                qmp("input-send-event",events=[{"type":"btn","data":{"button":"wheel-down","down":False}}])
            time.sleep(.5)
            click_label(frame,"QAUSB",timeout=45,case_sensitive=True)
            wait_for("DEVICE_USB_MOUNTED",45,attempt)
            wait_for("DEVICE_PLACES_DONE",45,attempt)
            if attempt == 1:
                for app in ("tuxupdate", "plasma-discover"):
                    wait_for("APP_"+app,90)
                    qmp("screendump",filename=str((out/f"{app}.ppm").absolute()))
                if peripheral_native:
                    verify_update_state("AVAILABLE")
                    import array
                    wait_for("PERIPHERAL_SOUND_KCM",90)
                    click_label(out/"sound-kcm.ppm","Test",timeout=45,case_sensitive=True)
                    # Verify real non-silent PCM after each native left/right
                    # speaker click, not merely a rendered button or a loaded
                    # library. The device delivers signed stereo 16-bit PCM.
                    for label in ("Front Left","Front Right"):
                        assert audio_capture.is_file()
                        start=max(44,audio_capture.stat().st_size)
                        start += (4-(start-44)%4)%4
                        click_label(out/f"sound-{label.lower().replace(' ','-')}.ppm",label,timeout=20,case_sensitive=True)
                        end=time.monotonic()+10
                        while time.monotonic()<end:
                            with audio_capture.open("rb") as f:
                                f.seek(start)
                                payload=f.read()
                            data=array.array("h")
                            data.frombytes(payload[:len(payload)//4*4])
                            if sys.byteorder=="big": data.byteswap()
                            selected=0 if label=="Front Left" else 1
                            target=sum(abs(v) for v in data[selected::2])
                            other=sum(abs(v) for v in data[1-selected::2])
                            if sum(abs(v)>128 for v in data[selected::2])>100 and target>max(other*2,10000):
                                print("QA_PERIPHERAL_PCM",label,"channel energy",target,other,flush=True)
                                break
                            time.sleep(.25)
                        else:
                            raise RuntimeError("Native speaker test produced no PCM: "+label)
                        time.sleep(3)
                        frame=out/f"sound-{label.lower().replace(' ','-')}-result.ppm"
                        qmp("screendump",filename=str(frame.absolute()))
                        visible=subprocess.check_output(["tesseract",str(frame),"stdout","--psm","11"],text=True,stderr=subprocess.DEVNULL).lower()
                        if "no such driver" in visible or "unable to play" in visible:
                            raise RuntimeError("Native speaker test rendered an audio error")
                    press("esc")
                    qmp("send-key",keys=[{"type":"qcode","data":"alt"},{"type":"qcode","data":"f4"}],**{"hold-time":60})
                    wait_for("PERIPHERAL_PRINTER_KCM",90)
                    frame=out/"printer-kcm.ppm"
                    end=time.monotonic()+45
                    while time.monotonic()<end:
                        qmp("screendump",filename=str(frame.absolute()))
                        visible=subprocess.check_output(["tesseract",str(frame),"stdout","--psm","11"],text=True,stderr=subprocess.DEVNULL).lower()
                        if "no printers" in visible and "set up" in visible and "add" in visible:
                            if any(msg in visible for msg in ("support package","install it","packagekit","printing services not available")):
                                raise RuntimeError("Native printer settings report missing support")
                            break
                        time.sleep(1)
                    else:
                        raise RuntimeError("Native printer controls did not render")
                    print("QA_PERIPHERAL_PRINTER_UI",flush=True)
                    # Use the actual Add entry point; restrict OCR to the
                    # toolbar because the empty-screen explanation also says Add.
                    for label in ("Add…","Add...","Add"):
                        try:
                            click_label(out/"printer-add.ppm",label,timeout=3,case_sensitive=True,upper_fraction=.48)
                            break
                        except RuntimeError:
                            pass
                    else:
                        raise RuntimeError("Could not locate native Add printer action")
                    wait_printer_page(out/"printer-add-authorized.ppm","set up a printer connection")
                    print("QA_PERIPHERAL_CUPS_NATIVE_ADD",flush=True)
                    close_native()
                    wait_for("PERIPHERAL_CUPS_ADMIN_NORMAL_DENIED",90)
                    wait_for("PERIPHERAL_PRINTER_TESTPAGE",60)
                    click_label(out/"printer-real-queue.ppm","TuxOSQA",timeout=45,case_sensitive=True)
                    wait_printer_page(out/"printer-testpage-controls.ppm","print test page")
                    click_label(out/"printer-testpage-click.ppm","Print Test Page",timeout=45,case_sensitive=True)
                    candidates=wait_for_print_document(printer_spool,90)
                    print("QA_PERIPHERAL_REAL_TEST_PRINT",candidates,flush=True)
                    close_native()
                    wait_for("PERIPHERAL_DRIVER_CATALOG",150)
                    wait_for("PERIPHERAL_DRIVER_AUTH",90)
                    frame=out/"printer-driver-polkit.ppm"
                    deadline=time.monotonic()+70
                    while time.monotonic()<deadline:
                        qmp("screendump",filename=str(frame.absolute()))
                        rendered=subprocess.check_output(["tesseract",str(frame),"stdout","--psm","12"],text=True,stderr=subprocess.DEVNULL).lower()
                        if "authenticating as root" in rendered:
                            raise RuntimeError("Printer authorization selected root")
                        if "password" in rendered and re.search(r"authenticating as[^\n]*\bastronaut\b", rendered):
                            for key in password: press(key)
                            press("ret")
                            break
                        time.sleep(2)
                    else:
                        raise RuntimeError("No native installed-administrator printer authorization prompt")
                    wait_for("PERIPHERAL_DRIVER_REAL_INSTALL",330)
                    wait_for("PERIPHERAL_SCOPED_PRINT",300)
                    # This separate spool started empty, so an old first
                    # test page (even with the same file name) cannot satisfy
                    # the actual scoped-print assertion.
                    current=wait_for_print_document(scoped_printer_spool,30)
                    print("QA_PERIPHERAL_REAL_PRINT_WITH_EXTENSION",current,flush=True)
                    for key,spool in lifecycle_spools.items():
                        wait_for("PERIPHERAL_DRIVER_"+key,420)
                        extra=wait_for_print_document(spool,30)
                        print("QA_PERIPHERAL_REAL_PRINT_"+key.upper(),extra,flush=True)
                    wait_for("PERIPHERAL_SCOPED_PRINTER_EXTENSION",300)
                    wait_for("PERIPHERAL_NATIVE_DONE",60)
                if kcm_runtime:
                    wait_for("APP_BACKUP_KCM",120)
                    click_label(out/"backup-kcm.ppm","Help")
                    time.sleep(1)
                    qmp("screendump",filename=str((out/"backup-kcm-help.ppm").absolute()))
                    press("esc")
                    # Let the popup fully close before tapping its former
                    # background. Status polling is no longer interactive.
                    time.sleep(1)
                    click_label(out/"backup-kcm.ppm","Restore files")
                    # The selected backup opens directly to its personal files.
                    time.sleep(3)
                    folder_anchor=click_label(out/"backup-kcm-restore.ppm","Documents",timeout=60,require_enabled=True)
                    # Verify real child AND parent are simultaneously visible.
                    # Allow the real Restic listing to complete; do not tap again,
                    # since that might collapse a successfully expanded folder.
                    for _ in range(45):
                        qmp("screendump",filename=str((out/"backup-kcm-browse.ppm").absolute()))
                        if restore_tree_visible(out/"backup-kcm-browse.ppm",folder_anchor):
                            break
                        time.sleep(1)
                    else:
                        raise RuntimeError("Actual backup snapshot browser did not render")
                    qmp("send-key",keys=[{"type":"qcode","data":"alt"},{"type":"qcode","data":"f4"}],**{"hold-time":60})
                    wait_for("BACKUP_REVIEWED",30)
                    wait_for("APP_USERS_KCM", 60)
                    qmp("screendump", filename=str((out/"users-kcm.ppm").absolute()))
                    # A desktop has sparse, independently laid-out labels.
                    # Default paragraph segmentation joined "Add user" and
                    # misread the account name in a genuine rendered frame.
                    page = subprocess.check_output(
                        ["tesseract", str(out/"users-kcm.ppm"), "stdout", "--psm", "11"],
                        text=True, stderr=subprocess.DEVNULL).lower()
                    if not all(text in page for text in
                               ("add user", "astronaut", "change password", "change picture")):
                        raise RuntimeError("Installed native KCM controls not visible")
                    # Capture the real, empty Add user dialog before the
                    # private QA credential channel is opened. Locate the
                    # rendered button by OCR instead of a fixed pixel position.
                    import csv
                    import io
                    words = subprocess.check_output(
                        ["tesseract", str(out/"users-kcm.ppm"), "stdout", "--psm", "11", "tsv"],
                        text=True, stderr=subprocess.DEVNULL)
                    lines = {}
                    for word in csv.DictReader(io.StringIO(words), delimiter="\t"):
                        if word["text"].strip():
                            key = tuple(word[k] for k in ("page_num", "block_num", "par_num", "line_num"))
                            lines.setdefault(key, []).append(word)
                    add_buttons = []
                    for line in lines.values():
                        for i in range(len(line)-1):
                            if [w["text"].lower().strip("+") for w in line[i:i+2]] == ["add", "user"]:
                                add_buttons.append(line[i:i+2])
                    if len(add_buttons) != 1:
                        raise RuntimeError("Add user button not unambiguously rendered")
                    left, right = add_buttons[0]
                    x = (int(left["left"]) + int(right["left"]) + int(right["width"])) / 2
                    y = int(left["top"]) + int(left["height"]) / 2
                    with Image.open(out/"users-kcm.ppm") as picture:
                        width, height = picture.size
                    qmp("input-send-event", events=[
                        {"type": "abs", "data": {"axis": "x", "value": int(x*32767/width)}},
                        {"type": "abs", "data": {"axis": "y", "value": int(y*32767/height)}}])
                    time.sleep(.25)
                    qmp("input-send-event", events=[{"type": "btn", "data": {"button": "left", "down": True}}])
                    time.sleep(.14)
                    qmp("input-send-event", events=[{"type": "btn", "data": {"button": "left", "down": False}}])
                    dialog = out/"users-kcm-add.ppm"
                    for _ in range(20):
                        qmp("screendump", filename=str(dialog.absolute()))
                        text = subprocess.check_output(["tesseract", str(dialog), "stdout", "--psm", "11"],
                                                       text=True, stderr=subprocess.DEVNULL).lower()
                        if all(label in text for label in ("full name", "username", "repeat password", "account type", "cancel")):
                            break
                        time.sleep(.5)
                    else:
                        raise RuntimeError("Native Add user dialog not rendered")
                    print("QA_KCM_ADD_DIALOG_RENDERED", flush=True)
                    press("esc")
                    wait_for("KCM_CREDENTIAL_CHANNEL", 60)
                    with kcm_channel as channel:
                        test_credentials = ["".join(secrets.choice(string.ascii_lowercase+string.digits)
                                                   for _ in range(32)) for _ in range(2)]
                        channel.sendall(("\n".join([password, *test_credentials])+"\n").encode())
                        wait_for("KCM_CREDENTIALS_RECEIVED", 15)
                    # Exercise the real polkit agent, never install a permissive
                    # test policy or run the KCM as root. Read only rendered text.
                    deadline = time.monotonic()+1800
                    switch_logins = set()
                    prompt_seen = False
                    authorized = 0
                    while time.monotonic() < deadline:
                        output = serial.read_text(errors="replace")
                        if "QA_FAIL" in output:
                            # Show only bounded, known QA markers. Do not dump
                            # the serial log or PAM/user-manager environments.
                            for line in output.splitlines():
                                if line.startswith(("QA_KCM_", "QA_SWITCH_", "QA_HOME_", "QA_FAIL_")):
                                    print(line, flush=True)
                            raise RuntimeError("Installed KCM lifecycle failed")
                        if "QA_AVATAR_VISUAL_READY" in output:
                            assert os.environ.get("TUXOS_AVATAR_NATIVE")=="1"
                            assert "QA_AVATAR_INSTALLED_PACKAGE_EXEC" in output and authorized
                            from greeter_ocr import locate
                            screen=out/"avatar-patched.ppm"
                            end=time.monotonic()+75
                            while time.monotonic()<end:
                                press("shift")
                                time.sleep(.5)
                                qmp("screendump",filename=str(screen.absolute()))
                                if all(locate(screen,name) for name in ("Astronaut","Cosmonaut","Password")):
                                    break
                            else:
                                raise RuntimeError("Installed greeter did not render both accounts")
                            def select_label(frame,name):
                                end=time.monotonic()+45
                                while time.monotonic()<end:
                                    press("shift")
                                    time.sleep(.5)
                                    qmp("screendump",filename=str(frame.absolute()))
                                    point=locate(frame,name)
                                    if not point: continue
                                    x,y=point
                                    with Image.open(frame) as original:
                                        w,h=original.size
                                    qmp("input-send-event",events=[
                                        {"type":"abs","data":{"axis":"x","value":int(x*32767/w)}},
                                        {"type":"abs","data":{"axis":"y","value":int(y*32767/h)}}])
                                    time.sleep(.25)
                                    qmp("input-send-event",events=[{"type":"btn","data":{"button":"left","down":True}}])
                                    time.sleep(.14)
                                    qmp("input-send-event",events=[{"type":"btn","data":{"button":"left","down":False}}])
                                    return point
                                raise RuntimeError("Actual account unavailable: "+name)
                            def green_fraction(name,frame):
                                select_label(frame,name)
                                time.sleep(1)
                                x,y=select_label(frame,name)
                                time.sleep(1)
                                qmp("screendump",filename=str(frame.absolute()))
                                with Image.open(frame) as im:
                                    pic=im.convert("RGB")
                                    radius=int(pic.height*.04)
                                    cy=y-pic.height*.12
                                    region=pic.crop((int(x-radius),int(cy-radius),int(x+radius),int(cy+radius)))
                                    pixels=list(region.getdata())
                                    return sum(g>170 and r<100 and b<140 for r,g,b in pixels)/len(pixels)
                            selected=green_fraction("Astronaut",out/"avatar-astronaut.ppm")
                            other=green_fraction("Cosmonaut",out/"avatar-cosmonaut.ppm")
                            print("QA_AVATAR_VISUAL_GREEN_FRACTION",selected,other,flush=True)
                            assert selected>.65 and other<.1
                            assert "QA_FAIL" not in serial.read_text(errors="replace")
                            print("QA_AVATAR_INSTALLED_MODEL_VISUAL_VALIDATION_COMPLETE",flush=True)
                            sys.exit(0)
                        if "QA_GRAPHICAL_GUARD_COMPLETE" in output:
                            assert os.environ.get("TUXOS_GUARD_NATIVE")=="1"
                            assert all(marker in output for marker in ("QA_GRAPHICAL_GUARD_INSTALLED_ELF",
                                "QA_GRAPHICAL_WRONG_PASSWORD_DENIED","QA_GRAPHICAL_LEGACY_SPARSE_COMMITMENT",
                                "QA_GRAPHICAL_ENOSPC_DENIED"))
                            assert authorized
                            qmp("screendump",filename=str((out/"guard-rejected.ppm").absolute()))
                            for line in output.splitlines():
                                if line.startswith("QA_GRAPHICAL_"):
                                    print(line,flush=True)
                            sys.exit(0)
                        if "QA_KCM_RUNTIME" in output:
                            break
                        # The disposable guest drives the actual seat and lock
                        # transitions. Select the rendered account before
                        # sending its credential; never assume a selected user.
                        switch_targets = (("LEGACY_ADMIN","Astronaut",password),
                                          ("THIRD","Orion",test_credentials[0]),
                                          ("THIRD_FRESH","Orion",test_credentials[0]),
                                          ("ADMIN_AFTER_THIRD","Astronaut",password),
                                          ("ADMIN_THIRD_REUSE","Astronaut",password),
                                          ("NORMAL_BAD","Cosmonaut","definitelywrongqa"),
                                          ("LEGACY_ENOSPC","Cosmonaut",test_credentials[1]),
                                          ("NORMAL", "Cosmonaut", test_credentials[1]),
                                          ("ADMIN", "Astronaut", password),
                                          ("NORMAL_RETURN", "Cosmonaut", test_credentials[1]),
                                          ("ADMIN_RETURN", "Astronaut", password),
                                          ("NORMAL_FRESH", "Cosmonaut", test_credentials[1]),
                                          ("ADMIN_REUSE", "Astronaut", password))
                        pending = next(((label, name, credential) for label, name, credential in switch_targets
                                        if label not in switch_logins and
                                        "QA_SWITCH_LOGIN_" + label + "\n" in output), None)
                        if pending:
                            label, name, credential = pending
                            screen = out / ("switch-" + label.lower() + ".ppm")
                            # As on the first installed login, Plasma may
                            # start with only its clock/wallpaper visible. The
                            # seat is registered before controls render; wake
                            # with a non-printing key and require the actual
                            # controls before clicking a specific account.
                            if label=="NORMAL" and "QA_GRAPHICAL_WRONG_PASSWORD_DENIED" in output:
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
                                qmp("send-key",keys=[{"type":"qcode","data":"ctrl"},{"type":"qcode","data":"a"}],**{"hold-time":60})
                                press("backspace")
                                time.sleep(.5)
                            wake_deadline = time.monotonic() + 45
                            while time.monotonic() < wake_deadline:
                                qmp("screendump", filename=str(screen.absolute()))
                                greeter_text = subprocess.check_output(
                                    ["tesseract", str(screen), "stdout", "--psm", "11"],
                                    text=True, stderr=subprocess.DEVNULL).lower()
                                if not all(word in greeter_text for word in ("password", "restart", "shut down")):
                                    # The native single-account screen contains
                                    # all controls; PSM11 misses its smaller
                                    # empty Password placeholder. Require all
                                    # exact words in a second actual OCR pass.
                                    greeter_text = subprocess.check_output(
                                        ["tesseract",str(screen),"stdout","--psm","12"],
                                        text=True,stderr=subprocess.DEVNULL).lower()
                                if all(word in greeter_text for word in ("password", "restart", "shut down")):
                                    (out / ("switch-" + label.lower() + "-awake.ppm")).write_bytes(screen.read_bytes())
                                    print("QA_SWITCH_GREETER_RENDERED", label, flush=True)
                                    break
                                press("shift")
                                time.sleep(1)
                            else:
                                for line in serial.read_text(errors="replace").splitlines():
                                    if line.startswith(("QA_SWITCH_", "QA_HOME_", "QA_KCM_")):
                                        print(line, flush=True)
                                raise RuntimeError("Switch greeter controls did not appear after wake: " + label)
                            click_label(screen, name, timeout=45, case_sensitive=True, wake_greeter=True)
                            click_label(screen, "Password", timeout=15, case_sensitive=True, wake_greeter=True)
                            for key in credential:
                                press(key)
                            press("ret")
                            switch_logins.add(label)
                            time.sleep(2)
                            continue
                        frame = out/"kcm-polkit-current.ppm"
                        qmp("screendump", filename=str(frame.absolute()))
                        rendered = subprocess.check_output(["tesseract", str(frame), "stdout", "--psm", "11"],
                                                           text=True, stderr=subprocess.DEVNULL).lower()
                        prompt = ("authentication" in rendered or "authenticate" in rendered) and "password" in rendered
                        if prompt and not prompt_seen:
                            (out/"kcm-polkit.ppm").write_bytes(frame.read_bytes())
                            # The former prompt selected locked root instead of
                            # the installed administrator. Never type the QA
                            # password without observing that identity.
                            # The smaller identity line can be dropped by
                            # paragraph segmentation. Require the actual
                            # identity line in sparse OCR, never guess it.
                            if "authenticating as root" in rendered:
                                raise RuntimeError("Polkit selected root instead of the installed administrator")
                            if not re.search(r"authenticating as[^\n]*\bastronaut\b", rendered):
                                alternate = subprocess.check_output(
                                    ["tesseract", str(frame), "stdout", "--psm", "12"],
                                    text=True, stderr=subprocess.DEVNULL).lower()
                                if "authenticating as root" in alternate:
                                    raise RuntimeError("Polkit selected root instead of the installed administrator")
                                if not re.search(r"authenticating as[^\n]*\bastronaut\b", alternate):
                                    time.sleep(2)
                                    continue # Never enter credentials on an unreadable prompt.
                            for key in password:
                                press(key)
                            press("ret")
                            authorized += 1
                            prompt_seen = True
                        elif not prompt:
                            prompt_seen = False
                        time.sleep(2)
                    else:
                        raise TimeoutError("Installed KCM lifecycle or authorization did not complete")
                    if not authorized:
                        raise RuntimeError("No real polkit authorization prompt observed")
                    for marker in ("KCM_LUKS_PASSWORD", "KCM_PAM_LOGIN", "KCM_AVATAR_SYNC", "KCM_POLKIT_DENIED", "SWITCH_NORMAL_TO_ADMIN", "SWITCH_ADMIN_TO_NORMAL", "SWITCH_SESSION_ISOLATION"):
                        wait_for(marker, 5)
                    print("QA_KCM_REAL_POLKIT_AUTHORIZATION", flush=True)
                    (out/"kcm-polkit-current.ppm").unlink(missing_ok=True)
            if dirty_slot_native and attempt==1:
                verify_update_state("DIRTY")
                verify_update_state("INSTALLED")
            if peripheral_native and attempt==1:
                verify_update_state("ACQUIRED")
                verify_update_state("INSTALLED")
            if peripheral_native and attempt==2:
                wait_for("PERIPHERAL_CUPS_OTA_MIGRATION",240)
                verify_update_state("CURRENT")
            wait_for(result,600)
            if kcm_runtime and attempt > 1:
                wait_for("KCM_AVATAR_PERSISTED", 10, occurrence=attempt-1)
            if disk_bus == "usb":
                wait_for("USB_MOUNTS_OK", 10, attempt)
                wait_for("USB_ORDER_OK", 10, attempt)
                check_guard(result)
            if attempt == 1:
                wait_for("LOCKED",110)
        for marker in ("REJECTED","TUXUPDATE_NAVIGATION","USER_UPDATE_PERMISSIONS","PROVIDER_TRANSFER","APP_tuxupdate","APP_plasma-discover","STAGED","LOCKED","EFI_MIGRATED","UPDATED","ROLLED_BACK"):
            if "QA_"+marker not in serial.read_text(errors="replace"):
                raise RuntimeError("Missing evidence for "+marker)
        if peripheral_native:
            for marker in ("PERIPHERAL_DRIVER_REAL_INSTALL","PERIPHERAL_DRIVER_TAMPER_REJECTED",
                           "PERIPHERAL_DRIVER_OTA_DISABLED","PERIPHERAL_DRIVER_ROLLBACK_REMOVAL",
                           "PERIPHERAL_DRIVER_AUTO_RESTART","PERIPHERAL_DRIVER_FAULT_missing",
                           "PERIPHERAL_DRIVER_FAULT_partial","PERIPHERAL_DRIVER_FAULT_failure",
                           "PERIPHERAL_DRIVER_FAULT_timeout","PERIPHERAL_DRIVER_FAULT_RECOVERY"):
                if "QA_"+marker not in serial.read_text(errors="replace"):
                    raise RuntimeError("Missing printer transaction evidence for "+marker)
        if dirty_slot_native:
            for marker in ("DIRTY_NATIVE_PARTIAL","DIRTY_CLI_REJECTED","DIRTY_BUS_GUARDS","DIRTY_GUI_RECOVERED"):
                if "QA_"+marker not in serial.read_text(errors="replace"):
                    raise RuntimeError("Missing dirty-slot evidence for "+marker)
        if disk_bus == "virtio" and "QA_USER_OTA" not in serial.read_text(errors="replace"):
            raise RuntimeError("Missing unprivileged OTA evidence")
        for line in serial.read_text(errors="replace").splitlines():
            if line.startswith("QA_") or "status:      verified" in line:
                print(line)
    finally:
        if locals().get("kcm_channel") is not None:
            kcm_channel.close()
        for printer_proc, printer_log in locals().get("printer_servers", []):
            printer_proc.terminate()
            printer_proc.wait(15)
            printer_log.close()
        proc.terminate()
        proc.wait(15)

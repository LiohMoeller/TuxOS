"""Boot an ephemeral VM. The only writable guest disk is created here."""
import pathlib, tempfile, time, subprocess, socket, json, sys
from pathlib import Path

out = Path("evidence")
out.mkdir(exist_ok=True)
iso, = Path("dist").glob("*.iso")
with tempfile.TemporaryDirectory() as tmp:
    disk = Path(tmp, "target.raw")
    disk.touch()
    disk.open("rb+").truncate(64 * 1024**3)
    mon = tmp + "/qmp"
    serial = out/"serial.txt"
    serial.touch()
    proc = subprocess.Popen(["qemu-system-x86_64","-machine","q35,accel=kvm","-cpu","host",
        "-m","6144","-smp","2","-display","none","-vga","virtio","-drive","if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd","-drive","if=pflash,format=raw,snapshot=on,file=/usr/share/OVMF/OVMF_VARS_4M.fd",
        "-nic","user,model=virtio-net-pci","-drive",f"file={disk},format=raw,if=none,id=ssd","-device","virtio-blk-pci,drive=ssd,serial=TUXOSTEST",
        "-cdrom",str(iso),"-boot","once=d","-serial","file:"+str(serial),"-qmp",f"unix:{mon},server=on,wait=off"])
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
        qmp("qmp_capabilities")
        for n in range(240):
            if proc.poll() is not None: raise RuntimeError("VM exited")
            if n in (15,55,120,239):
                qmp("screendump",filename=str((out/f"boot-{n}.ppm").absolute()))
            if "TUXOS_PLASMA_READY" in serial.read_text(errors="replace"):
                qmp("screendump",filename=str((out/"live.ppm").absolute()))
                break
            time.sleep(1)
        else: raise TimeoutError("Plasma readiness probe failed")
    finally:
        proc.terminate()
        proc.wait(15)

"""Read-only state observations alongside actual native UI input on disposable QA VM."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

assert Path("/sys/class/dmi/id/product_name").read_text().strip() == "TUXOS-CI"
assert "IMAGE_VERSION=20261229142107" in Path("/usr/lib/os-release").read_text()
assert subprocess.check_output(["lsblk", "-dnro", "SERIAL", "/dev/vda"], text=True).strip() == "TUXOSTEST"
inbox=Path("/var/lib/tuxos/inbox")
assert "ro" in subprocess.check_output(["findmnt", "-nro", "OPTIONS", str(inbox)], text=True).strip().split(",")
assert subprocess.check_output(["dpkg-query","-W","-f=${Version}","print-manager"],text=True)=="6:6.7.4-2"
assert subprocess.check_output(["dpkg-query","-W","-f=${Version}","plasma-keyboard"],text=True)=="6.7.4-3"
uid=subprocess.check_output(["id","-u","astronaut"],text=True).strip()
user=["runuser","-u","astronaut","--","env",f"XDG_RUNTIME_DIR=/run/user/{uid}",
      f"DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/{uid}/bus"]
def cmd(*args):
    return subprocess.check_output(user+list(args),text=True,stderr=subprocess.STDOUT)
def run(*args):
    subprocess.run(user+list(args),check=True,stdout=subprocess.DEVNULL)
catalog=cmd("lpinfo","-h","/run/cups/cups.sock","-m")
print("QA_KEYBOARD_DRIVER_CATALOG_BEGIN",flush=True)
for line in catalog.splitlines():
    if re.search(r"Brother.*DCP-L25",line,re.I):print(line,flush=True)
print("QA_KEYBOARD_DRIVER_CATALOG_END",flush=True)
def match(name):
    rows=[line.split(maxsplit=1)[0] for line in catalog.splitlines() if name in line and "brlaser" in line.lower()]
    assert rows, name
    return rows[0]
# Seed a real disposable queue via existing CUPS privileges, no network print.
run("lpadmin","-h","/run/cups/cups.sock","-p","QAKeyboard","-D","QAKeyboard","-E","-v","socket://127.0.0.1:9100","-m",match("DCP-L2500D"))
ppd=Path("/etc/cups/ppd/QAKeyboard.ppd")
def state():
    data=ppd.read_bytes()
    labels={k:v for k,v in re.findall(r'^\*(NickName|ModelName|PCFileName):\s*([^\r\n]+)',data.decode(errors="replace"),re.M)}
    locales=cmd("kreadconfig6","--file","plasmakeyboardrc","--group","General","--key","enabledLocales").strip()
    return {"ppd":labels,"ppd_sha256":hashlib.sha256(data).hexdigest(),"locales":locales}
units=[]
def start(kind):
    assert kind in ("printer","locale")
    unit="qa-keyboard-"+str(len(units)+1)
    module={"printer":"kcm_printer_manager","locale":"kcm_plasmakeyboard"}[kind]
    run("systemd-run","--user","--unit="+unit,"--property=Type=exec","kcmshell6",module)
    units.append(unit+".service")
def stop():
    if units:
        run("systemctl","--user","stop",units[-1])
port=Path("/dev/virtio-ports/org.tuxos.kcm-qa")
try:
    with port.open("r+b",buffering=0) as channel:
        print("QA_KEYBOARD_DIAGNOSTIC_READY",flush=True)
        # Only commands in this local allowlist; no credentials or shell execution.
        for line in iter(channel.readline,b""):
            action=line.strip().decode("ascii")
            if action=="state":result=state()
            elif action in ("printer","locale"):start(action);result={"started":action}
            elif action=="stop":stop();result={"stopped":True}
            elif action=="done":
                channel.write(b'{"done":true}\n');break
            else:raise ValueError("unexpected diagnostic command")
            channel.write((json.dumps(result)+"\n").encode())
    print("QA_KEYBOARD_DIAGNOSTIC_DONE",flush=True)
finally:
    for unit in units:
        subprocess.run(user+["systemctl","--user","stop",unit],check=False)
    run("lpadmin","-h","/run/cups/cups.sock","-x","QAKeyboard")

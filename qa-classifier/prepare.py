"""Inspect the actual unprivileged classifier inputs in an isolated exact signed VM."""
from pathlib import Path
guestpath=Path("work/classifier-qa/kcm-guest.py")
guest=guestpath.read_text()
needle='    probe_run("lifecycle", ["--legacy"] if legacy else [], b"\\n".join(values)+b"\\n")'
if guest.count(needle)!=1:
    needle='    probe_run("lifecycle", ["--legacy"] if legacy else [], b"\\n".join(values) + b"\\n")'
assert guest.count(needle)==1
diagnostic=r'''
import json,os,stat
from pathlib import Path
from PyQt6.QtCore import QDir
import dbus
home=Path("/home")
print("QA_CLASSIFIER_ACCESS",os.access(home,os.R_OK|os.X_OK),flush=True)
d=QDir("/home")
flags=QDir.Filter.AllEntries|QDir.Filter.Hidden|QDir.Filter.System|QDir.Filter.NoDotAndDotDot
items=d.entryInfoList(["*.home"],flags)
print("QA_CLASSIFIER_QDIR",[(i.fileName(),i.isFile(),i.isSymLink()) for i in items],flush=True)
print("QA_CLASSIFIER_STAT",[(p.name,stat.S_ISREG(p.lstat().st_mode),p.lstat().st_dev==home.stat().st_dev) for p in home.iterdir() if p.name.endswith(".home")],flush=True)
machine=Path("/etc/machine-id").read_text().strip()
bus=dbus.SystemBus()
manager=dbus.Interface(bus.get_object("org.freedesktop.home1","/org/freedesktop/home1"),"org.freedesktop.home1.Manager")
for row in manager.ListHomes(timeout=10):
    name=str(row[0])
    data,incomplete,_=manager.GetUserRecordByName(name,timeout=10)
    record=json.loads(str(data))
    binding=record.get("binding",{}).get(machine,{})
    def select(obj,fields): return {k:obj.get(k) for k in fields if k in obj}
    fields=("userName","fileSystemType","storage","diskSize","autoResizeMode","rebalanceWeight","luksDiscard","luksOfflineDiscard")
    pm=record.get("perMachine")
    print("QA_CLASSIFIER_RECORD",name,"binding_machine_present",bool(binding),"incomplete",bool(incomplete),
          json.dumps(select(record,fields),sort_keys=True),
          "binding",json.dumps(select(binding,("storage","fileSystemType","imagePath","homeDirectory")),sort_keys=True),
          "perMachine_keys",sorted([sorted(v.keys()) for v in pm if isinstance(v,dict)]) if isinstance(pm,list) else type(pm).__name__,flush=True)
'''
guest=guest.replace(needle,'    subprocess.run(user_session+["python3","-c",'+repr(diagnostic)+'],check=True)\n    print("QA_CLASSIFIER_DIAG_COMPLETE",flush=True)\n    while True: time.sleep(1)\n')
guestpath.write_text(guest)
hostpath=Path("tests/boot.py")
host=hostpath.read_text()
needle='                        if "QA_KCM_RUNTIME" in output:\n                            break\n'
assert host.count(needle)==1
host=host.replace(needle,'''                        if "QA_CLASSIFIER_DIAG_COMPLETE" in output:
                            for line in output.splitlines():
                                if line.startswith("QA_CLASSIFIER_"):
                                    print(line,flush=True)
                            sys.exit(0)
'''+needle)
hostpath.write_text(host)

"""Drive the real, unprivileged wizard in the CI guest. Confirmation uses the independent graphical VT."""
from pathlib import Path
import subprocess
from PyQt6.QtCore import QObject, QTimer, QMetaObject, Qt, Q_ARG
from PyQt6.QtQuick import QQuickItem
from PyQt6.QtGui import QShortcut, QKeySequence

def exercise(window, controller):
    status = Path.home()/".tuxos-ci"
    def report(msg):
        # Publish complete markers atomically for the serial probe.
        pending = status.with_suffix('.tmp')
        pending.write_text(msg)
        pending.replace(status)
    def obj(name):
        return window.findChild(QQuickItem,name)
    def next_page():
        QMetaObject.invokeMethod(window,"next",Qt.ConnectionType.DirectConnection)
    def select_target():
        disks = controller.scan()["disks"]
        serials = [disk["id"].split("|")[3] for disk in disks]
        if sorted(serials) not in (["TUXOSTEST"], ["TUXOSGUARD", "TUXOSTEST"]):
            return False
        index = serials.index("TUXOSTEST")
        combo = obj("drives")
        combo.setProperty("currentIndex", index)
        # Never rely on the order of two independent scans.
        if window.property("selectedDiskId") != disks[index]["id"]:
            return False
        if len(disks) == 2:
            return (disks[index]["transport"] == "USB" and
                    combo.property("currentText").startswith("External USB drive"))
        return True

    def check_usb_unmount():
        disks = controller.scan()["disks"]
        if len(disks) != 2:
            return False
        if not select_target():
            raise ValueError("target")
        drive = next(d for d in disks if d["id"] == window.property("selectedDiskId"))
        if drive["available"]:
            subprocess.run(["udisksctl", "mount", "--no-user-interaction", "-b", drive["path"]],
                           check=True, timeout=15)
        QMetaObject.invokeMethod(window, "scan", Qt.ConnectionType.DirectConnection)
        if not select_target() or window.property("diskReady") or not obj("unmount").isVisible():
            raise ValueError("mounted target not gated")
        def done(ok):
            controller.unmounted.disconnect(done)
            def confirm_rescan():
                if (not ok or obj("drives").property("currentIndex") != -1
                        or not select_target() or not window.property("diskReady")):
                    report("DISK_ERROR")
                else:
                    report("DRIVE")
            QTimer.singleShot(400, confirm_rescan)
        controller.unmounted.connect(done)
        QMetaObject.invokeMethod(window, "unmountSelected", Qt.ConnectionType.DirectConnection)
        return True

    def step1():
        try:
            page = window.property("pageNo")
            if page not in (0, 1, 2, 3):
                report("NAV_ERROR")
                return
            if page == 3:
                if not select_target():
                    report("DISK_ERROR")
                    return
            next_page()
            if window.property("pageNo")!=page+1:
                report("NAV_ERROR")
                return
            if page == 2:
                if check_usb_unmount():
                    return
                if not select_target():
                    report("DISK_ERROR")
                    return
            if page == 3:
                obj("full").setProperty("text","Astrunaut")
                obj("user").setProperty("text","Astronaut")
                if obj("user").property("text") != "astronaut":
                    raise ValueError("case")
                obj("pass").forceActiveFocus()
            marker=("KEYBOARD", "REGION", "DRIVE", "ACCOUNT")[page]
            QTimer.singleShot(400,lambda:report(marker))
        except Exception as err:
            import traceback
            print(type(err).__name__,traceback.extract_tb(err.__traceback__)[-1].lineno,flush=True)
            report("NAV_ERROR")
    def review():
        if window.property("pageNo")==4:
            secret=obj("pass").property("text")
            if len(secret) not in (8,24): report("INPUT_ERROR"); return
            obj("repeatPass").setProperty("text",secret)
            if not obj("nextButton").isEnabled():
                report("INPUT_ERROR")
                return
            next_page()
            report("CONFIRM" if window.property("pageNo") == 5 else "INPUT_ERROR")
    def approve():
        if window.property("pageNo")==5:
            next_page()
    def language():
        if window.property("pageNo")==0:
            index=(window.property("lang")+1)%8
            QMetaObject.invokeMethod(window,"selectLanguage",Qt.ConnectionType.DirectConnection,Q_ARG("QVariant",index))
            QTimer.singleShot(400,lambda:report("LANG"+str(index)))
    for key,callback in [("F9",language),("F6",step1),("F7",review),("F8",approve)]:
        shortcut=QShortcut(QKeySequence(key),window)
        shortcut.activated.connect(callback)
        setattr(window, "key"+key,shortcut)
    controller.confirming.connect(lambda:report("CONSOLE"))
    controller.stage.connect(lambda n:report("STEP"+str(n)))
    controller.result.connect(lambda ok,d:report("INSTALLED" if ok else "FAIL "+d))
    QTimer.singleShot(1000,lambda:report("WIZARD"))

"""Drive the real, unprivileged wizard in the CI guest. Confirmation is a QMP keypress."""
from pathlib import Path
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
                if not select_target():
                    report("DISK_ERROR")
                    return
            if page == 3:
                obj("full").setProperty("text","Astrunaut")
                obj("user").setProperty("text","astronaut")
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
            if len(secret)!=24: report("INPUT_ERROR"); return
            obj("repeatPass").setProperty("text",secret)
            next_page()
            report("CONFIRM")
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

"""Drive the real, unprivileged wizard in the CI guest. Confirmation uses the independent graphical VT."""
from pathlib import Path
import subprocess
import os
from PyQt6.QtCore import QObject, QTimer, QMetaObject, Qt, Q_ARG, QLocale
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
            if page not in (0, 1, 8, 2, 3):
                report("NAV_ERROR")
                return
            if page == 3:
                if not select_target():
                    report("DISK_ERROR")
                    return
            if page == 8:
                selected=(window.property("languageIndex"),obj("layouts").property("currentText"))
                # Start the exact same desktop command while Welcome is running.
                duplicate=subprocess.run(["/usr/bin/python3","-I","/opt/installer/main.py"],
                    check=True,timeout=10,capture_output=True,text=True)
                if "TuxOS Welcome is already running" not in duplicate.stdout:
                    raise ValueError("duplicate Welcome instance")
                QMetaObject.invokeMethod(window,"chooseInstall",Qt.ConnectionType.DirectConnection)
                QMetaObject.invokeMethod(window,"back",Qt.ConnectionType.DirectConnection)
                if (window.property("pageNo")!=2 or obj("backButton").isVisible() or
                        obj("languages").isVisible() or obj("layouts").isVisible() or
                        not obj("timeZone").isVisible() or
                        selected!=(window.property("languageIndex"),obj("layouts").property("currentText"))):
                    raise ValueError("installation navigation/preferences")
            else:
                next_page()
            if page == 1 and window.property("restartConfirmationVisible"):
                report("LANGUAGE_CONFIRM")
                return
            if page == 1 and window.property("applyingLanguage"):
                report("SWITCHING")
                return
            expected={0:1,1:8,8:2,2:3,3:4}[page]
            if window.property("pageNo")!=expected:
                report("NAV_ERROR")
                return
            if page == 0:
                obj("keyboardTest").forceActiveFocus()
            if page == 2:
                if check_usb_unmount():
                    return
                if not select_target():
                    report("DISK_ERROR")
                    return
            if page == 3:
                obj("full").setProperty("text","Astronaut")
                obj("user").setProperty("text","Astronaut")
                if obj("user").property("text") != "astronaut":
                    raise ValueError("case")
                obj("pass").forceActiveFocus()
            marker={0:"KEYBOARD",1:"CHOICE",8:"REGION",2:"DRIVE",3:"ACCOUNT"}[page]
            QTimer.singleShot(400,lambda:report(marker))
        except Exception as err:
            import traceback
            print(type(err).__name__,traceback.extract_tb(err.__traceback__)[-1].lineno,flush=True)
            report("NAV_ERROR")
    def review():
        if window.property("restartConfirmationVisible"):
            QMetaObject.invokeMethod(window,"cancelLanguageRestart",Qt.ConnectionType.DirectConnection)
            if window.property("pageNo") != 1 or window.property("applyingLanguage"):
                report("NAV_ERROR")
            else:
                report("LANGUAGE_CANCEL")
            return
        if window.property("pageNo")==4:
            secret=obj("pass").property("text")
            if len(secret) not in (8,24): report("INPUT_ERROR"); return
            obj("repeatPass").setProperty("text",secret)
            if not obj("nextButton").isEnabled():
                report("INPUT_ERROR")
                return
            next_page()
            if not obj("copyWifi") or obj("copyWifi").property("checked"):
                report("INPUT_ERROR")
                return
            report("CONFIRM" if window.property("pageNo") == 5 else "INPUT_ERROR")
    def approve():
        if window.property("restartConfirmationVisible"):
            QMetaObject.invokeMethod(window,"confirmLanguageRestart",Qt.ConnectionType.DirectConnection)
            report("SWITCHING" if window.property("applyingLanguage") else "NAV_ERROR")
            return
        if window.property("pageNo")==5:
            next_page()
    def language():
        if window.property("pageNo") == 0:
            index=(window.property("lang")+1)%8
            variant=(0,3,5,7,9,10,11,12)[index]
            selector=obj("languages")
            if not selector or not selector.isVisible():
                report("NAV_ERROR")
                return
            # Exercise the callback of the actual visible language ComboBox.
            QMetaObject.invokeMethod(selector,"activated",Qt.ConnectionType.DirectConnection,Q_ARG("int",variant))
            if window.property("lang")!=index or window.property("languageIndex")!=variant or window.property("applyingLanguage"):
                report("NAV_ERROR")
                return
            QTimer.singleShot(400,lambda:report("LANG"+str(index)))
    def keymap():
        if window.property("pageNo") == 1:
            field=obj("keyboardTest")
            if field.property("text") != "z":
                report("INPUT_ERROR")
                return
            field.setProperty("text","")
            report("KEYMAP_OK")
    def try_system():
        if window.property("pageNo")==8:
            report("TRY")
            QMetaObject.invokeMethod(window,"chooseTry",Qt.ConnectionType.DirectConnection)
    for key,callback in [("F9",language),("F6",step1),("F7",review),("F8",approve),("F10",keymap),("F11",try_system)]:
        shortcut=QShortcut(QKeySequence(key),window)
        shortcut.activated.connect(callback)
        setattr(window, "key"+key,shortcut)
    controller.confirming.connect(lambda:report("CONSOLE"))
    controller.stage.connect(lambda n:report("STEP"+str(n)))
    controller.result.connect(lambda ok,d:report("INSTALLED" if ok else "FAIL "+d))
    def ready(attempt=0):
        if window.property("pageNo")==8:
            # Test the actual new desktop environment, not merely the translated wizard.
            try:
                pid=subprocess.check_output(["pgrep","-u",str(os.getuid()),"-x","plasmashell"],text=True).split()[0]
                environment=(Path("/proc")/pid/"environ").read_bytes().split(b"\0")
                expected=(QLocale.system().name() == "de_DE" and b"LANG=de_DE.UTF-8" in environment
                          and b"LANGUAGE=de" in environment and window.property("lang")==0)
            except (OSError, IndexError, subprocess.SubprocessError):
                expected=False
            if not expected and attempt < 10:
                QTimer.singleShot(1000,lambda:ready(attempt+1))
                return
            report("LOCALE_OK" if expected else "NAV_ERROR")
        else: report("WIZARD")
    QTimer.singleShot(1000,ready)

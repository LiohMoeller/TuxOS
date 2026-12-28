import sys, os, json, subprocess, zoneinfo
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from model import CATALOG_COLUMNS, LANGUAGES, LANGUAGE_CODES, REGIONS, LAYOUTS, validate, account_errors
from preferences import clean_preferences, read_state, save_state, matches_session, welcome_start_page
from PyQt6.QtCore import QMetaObject, Q_ARG, Qt, QObject, pyqtSlot, pyqtSignal, QLocale, QProcess, QUrl, QTimer, QLockFile, QStandardPaths
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon
from PyQt6.QtQuick import QQuickItem
from PyQt6.QtQml import QQmlApplicationEngine

class Controller(QObject):
    unmounted=pyqtSignal(bool)
    confirming=pyqtSignal()
    stage=pyqtSignal(int)
    result=pyqtSignal(bool,str)
    wifiTransferred=pyqtSignal(bool)
    languageFailed=pyqtSignal()
    def __init__(self, state_path=None):
        super().__init__()
        self.state_path=state_path or Path.home()/".local/state/tuxos/welcome.json"
        self.preferences=read_state(self.state_path)
        self.unmounter=QProcess(self)
        self.unmounter.finished.connect(lambda code, status: self.unmounted.emit(
            status == QProcess.ExitStatus.NormalExit and code == 0))
        self.unmounter.errorOccurred.connect(self.unmountError)
        self.process=QProcess(self)
        self.process.readyReadStandardOutput.connect(self.read)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.error)
        self.detail=""
        self.step=0

    @pyqtSlot(result="QVariantMap")
    def scan(self):
        try:
            return json.loads(subprocess.check_output([HERE/"backend","--list"],timeout=8))
        except Exception:
            return dict(disks=[],layout=[],minimum=0)

    def unmountError(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.unmounted.emit(False)

    @pyqtSlot(str)
    def unmount(self, identity):
        if self.unmounter.state() != QProcess.ProcessState.NotRunning:
            return
        self.unmounter.start(str(HERE/"backend"), ["--unmount"])
        self.unmounter.write(json.dumps(identity).encode())
        self.unmounter.closeWriteChannel()

    @pyqtSlot("QVariantMap", result="QVariantMap")
    def accountErrors(self, request):
        return account_errors(request)

    @pyqtSlot(str,result=bool)
    def keyboard(self,layout):
        if layout not in LAYOUTS: return False
        try:
            for k,v in (("Use","true"),("LayoutList",layout.split("(")[0]),("VariantList","fr" if layout == "ch(fr)" else "")):
                # KWin 6.7 watches KConfig notifications, not the old reloadConfig signal.
                subprocess.run(["kwriteconfig6","--notify","--file","kxkbrc","--group","Layout",
                                "--key",k,v],check=True,timeout=5)
            return True
        except (OSError, subprocess.SubprocessError): return False

    @pyqtSlot(str,int,result=bool)
    def needsRelogin(self, region, lang):
        return region in REGIONS and 0 <= lang < len(LANGUAGES) and not matches_session(
            QLocale.system().name(), os.environ.get("LANGUAGE",""), region, lang)

    @pyqtSlot(str,int,str,str,result=str)
    def applyPreferences(self, region, lang, layout, zone):
        try:
            prefs=clean_preferences(dict(region=region,language=lang,layout=layout,zone=zone))
            if not self.keyboard(layout):
                return "keyboard"
            restart=self.needsRelogin(region,lang)
            for group,key,value in (("Formats","LANG",region+".UTF-8"),
                                    ("Translations","LANGUAGE",LANGUAGE_CODES[lang])):
                subprocess.run(["kwriteconfig6","--file","plasma-localerc","--group",group,
                                "--key",key,value],check=True,timeout=5)
            save_state(self.state_path,prefs,pending=restart)
            self.preferences=prefs
            if restart:
                self.restart_pending=True
                QTimer.singleShot(500,self.restartSession)
                return "restart"
            return "ok"
        except (ValueError, OSError, subprocess.SubprocessError):
            return "error"

    def restartSession(self):
        # Use Plasma's normal logout path, not a forced compositor termination.
        self.logout=QProcess(self)
        self.logout.finished.connect(lambda code,status: self.restartFailed() if
            code != 0 or status != QProcess.ExitStatus.NormalExit else None)
        self.logout.errorOccurred.connect(lambda _error: self.restartFailed())
        self.logout.start("/usr/bin/busctl",["--user","--timeout=15","call",
            "org.kde.Shutdown","/Shutdown","org.kde.Shutdown","logout"])
        QTimer.singleShot(30000,self.restartFailed)

    def restartFailed(self):
        if not getattr(self,"restart_pending",False): return
        self.restart_pending=False
        # If logout is refused or timed out, don't leave a pending restart
        # which could loop at the next login.
        try: save_state(self.state_path,self.preferences)
        except (ValueError,OSError): pass
        self.languageFailed.emit()

    @pyqtSlot(str,int,str,str)
    def dismiss(self, region, lang, layout, zone):
        if "--smoke" not in sys.argv:
            try:
                prefs=self.preferences or clean_preferences(dict(region=region,language=lang,layout=layout,zone=zone))
                save_state(self.state_path,prefs,done=True)
            except (ValueError,OSError): pass

    @pyqtSlot(str,result=int)
    def strength(self,password):
        import pwquality
        settings=pwquality.PWQSettings()
        settings.minlen=8
        try: return max(1,settings.check(password,None,None))
        except pwquality.PWQError: return 0

    @pyqtSlot("QVariantMap",result=bool)
    def valid(self,request):
        try: validate(request,zones)
        except ValueError: return False
        return True

    @pyqtSlot("QVariantMap")
    def submit(self,request):
        if self.process.state()!=QProcess.ProcessState.NotRunning or not self.valid(request):
            self.result.emit(False,"Input")
            return
        self.detail=""
        self.step=0
        self.process.start("/usr/bin/pkexec",["/opt/installer/backend"])
        self.process.write(json.dumps(request).encode())
        self.process.closeWriteChannel()

    def read(self):
        while self.process.canReadLine():
            line=bytes(self.process.readLine()).decode().strip()
            if line=="confirm": self.confirming.emit()
            elif line in ("wifi copied","wifi skipped"):
                self.wifiTransferred.emit(line=="wifi copied")
            if line.startswith("error "): self.detail=line
            elif line.isdigit():
                self.step=int(line)
                self.stage.emit(self.step)

    def error(self,error):
        if error==QProcess.ProcessError.FailedToStart: self.result.emit(False,"pkexec")

    def finished(self,code,status):
        self.read()
        self.result.emit(code==0 and status==QProcess.ExitStatus.NormalExit and self.step==7,self.detail or "Exit "+str(code))

    @pyqtSlot()
    def poweroff(self):
        subprocess.run(["systemctl","poweroff"],check=False)

    @pyqtSlot()
    def reboot(self):
        subprocess.run(["systemctl","reboot"],check=False)

def launch():
    app=QApplication(sys.argv)
    # Both the autostart and the desktop shortcut use a single per-user lock.
    # QLockFile detects dead owners, so a confirmed live relogin can resume.
    instance_lock=None
    if "--smoke" not in sys.argv:
        runtime=QStandardPaths.writableLocation(QStandardPaths.StandardLocation.RuntimeLocation)
        if not runtime:
            print("Cannot locate the live user runtime directory",file=sys.stderr)
            return 1
        instance_lock=QLockFile(str(Path(runtime)/"tuxos-welcome.lock"))
        instance_lock.setStaleLockTime(0)
        if not instance_lock.tryLock(0):
            if instance_lock.error()==QLockFile.LockError.LockFailedError:
                print("TuxOS Welcome is already running",flush=True)
                return 0
            print("Cannot lock TuxOS Welcome",file=sys.stderr)
            return 1
    app.setApplicationName("TuxOS Welcome")
    app.setDesktopFileName("install")
    app.setWindowIcon(QIcon.fromTheme("tuxos"))
    engine=QQmlApplicationEngine()
    controller=Controller()
    locale=QLocale.system().name()
    stored={} if "--smoke" in sys.argv else controller.preferences
    auto="--autostart" in sys.argv
    if auto and stored.get("done") and not stored.get("pending"):
        return 0
    pending=auto and stored.get("pending")
    resume_page=0 if "--smoke" in sys.argv else welcome_start_page(stored,auto,locale,os.environ.get("LANGUAGE",""))
    resume=bool(pending and resume_page == 8)
    if pending:
        # Consume even when the locale did not take effect. Never relogin in a loop.
        save_state(controller.state_path,stored)
    initial=next((i for i,key in enumerate(("de","en","fr","it","es","nl","pt","ja")) if locale.startswith(key)),1)
    initial=stored.get("language",initial)
    local=Path("/etc/localtime").resolve().as_posix().split("/zoneinfo/")[-1]
    password_icons = all(not QIcon.fromTheme(icon).pixmap(22, 22).isNull() for icon in ("password-show-on", "password-show-off"))
    props=dict(bridge=controller, passwordIcons=password_icons, languages=LANGUAGES, regions=list(REGIONS), keyboards=LAYOUTS,
        mapping=list(REGIONS.values()),times=zones, initialLanguage=initial,
        initialRegion=stored.get("region",locale), initialLayout=stored.get("layout",""),
        initialZone=stored.get("zone",local if local in zones else "UTC"),
        resumePage=resume_page,
        languageResumeFailed=bool(pending and not resume), catalog=[x.split("|") for x in (HERE/"strings").read_text().splitlines()])
    if len(props["catalog"]) != len(LANGUAGES) or any(len(row) != CATALOG_COLUMNS or not all(row) for row in props["catalog"]):
        print("Incomplete installer translation catalog",file=sys.stderr)
        return 1
    for k,v in props.items(): engine.rootContext().setContextProperty(k,v)
    engine.load(QUrl.fromLocalFile(str(HERE/"Main.qml")))
    if not engine.rootObjects(): return 1
    if "--exercise" in sys.argv and (HERE/"guest.py").is_file():
        import guest
        guest.exercise(engine.rootObjects()[0],controller)
    if "--smoke" in sys.argv:
        from PyQt6.QtCore import QEventLoop
        window=engine.rootObjects()[0]
        def check():
            for width,height in [(640,450),(800,560),(1280,720),(1280,800),(1920,1080),(1920,1200)]:
                window.resize(width,height)
                for language in range(8):
                    window.setProperty("lang",language)
                    for page in range(9):
                        window.setProperty("pageNo",page)
                        app.processEvents()
                        navigation=window.findChild(QQuickItem,"stepList")
                        sidebar=window.findChild(QQuickItem,"sidebarContent")
                        brand=window.findChild(QQuickItem,"sidebarBrand")
                        if not navigation or not sidebar or not brand or navigation.height() <= 0 or navigation.y() + 2 < brand.y() + brand.height() or navigation.y() + navigation.height() > sidebar.height() + 2:
                            print("Clipped sidebar navigation",width,height,language,page,file=sys.stderr)
                            app.exit(4)
                            return
                        if page == 0:
                            features=window.findChild(QQuickItem,"welcomeFeatures")
                            greetings=window.findChild(QQuickItem,"greetings")
                            selector=window.findChild(QQuickItem,"languages")
                            if not features or not greetings or not greetings.isVisible() or greetings.height() <= 0 or features.height() <= 0 or not selector or not selector.isVisible() or selector.height() <= 0:
                                print("Welcome layout missing",width,height,language,file=sys.stderr)
                                app.exit(5)
                                return
                        if page == 1:
                            selector=window.findChild(QQuickItem,"languages")
                            keyboard=window.findChild(QQuickItem,"layouts")
                            if not selector or selector.isVisible() or not keyboard or not keyboard.isVisible():
                                print("Keyboard step should contain only the keyboard chooser",file=sys.stderr); app.exit(6); return
                        if page == 8:
                            # Give the translated/wrapped labels a layout pass
                            # before comparing both tiles in their real container.
                            settled = QEventLoop()
                            QTimer.singleShot(50, settled.quit)
                            settled.exec()
                            grid = window.findChild(QQuickItem, "welcomeActions")
                            try_card = window.findChild(QQuickItem, "tryTuxOS")
                            install_card = window.findChild(QQuickItem, "installTuxOS")
                            if (not grid or not try_card or not install_card
                                    or min(try_card.width(), install_card.width(), try_card.height(), install_card.height()) <= 0
                                    or abs(try_card.width() - install_card.width()) > 2
                                    or abs(try_card.height() - install_card.height()) > 2
                                    or abs(try_card.x()) > 2
                                    or abs(try_card.y()) > 2):
                                print("Welcome tiles must have equal dimensions", width, height, language, file=sys.stderr)
                                app.exit(6)
                                return
                            if grid.property("columns") == 2:
                                aligned = (abs(try_card.y() - install_card.y()) <= 2
                                           and abs(try_card.x() + try_card.width() + grid.property("columnSpacing") - install_card.x()) <= 2
                                           and abs(install_card.x() + install_card.width() - grid.width()) <= 2)
                            else:
                                aligned = (abs(try_card.x() - install_card.x()) <= 2
                                           and abs(try_card.y() + try_card.height() + grid.property("rowSpacing") - install_card.y()) <= 2
                                           and abs(install_card.width() - grid.width()) <= 2)
                            if not aligned or abs(install_card.y() + install_card.height() - grid.height()) > 2:
                                print("Welcome tiles are misaligned", width, height, language, file=sys.stderr)
                                app.exit(6)
                                return
                            for name, word in (("tryTuxOS",87),("installTuxOS",25),("liveShutdown",85),("liveRestart",27)):
                                button=window.findChild(QQuickItem,name)
                                card = name in ("tryTuxOS", "installTuxOS")
                                prop = "titleText" if card else "text"
                                if not button or not button.isVisible() or button.property(prop) != props["catalog"][language][word]:
                                    print("Live welcome action missing",width,height,language,name,file=sys.stderr)
                                    app.exit(6)
                                    return
                                if card:
                                    label = button.findChild(QQuickItem, name + "Title")
                                    detail = button.findChild(QQuickItem, name + "Detail")
                                    if (button.property("text") or not label or not label.isVisible()
                                            or label.property("text") != button.property("titleText") or label.height() <= 0
                                            or not detail or not detail.isVisible() or detail.property("text") != button.property("detail")
                                            or detail.height() <= 0
                                            or label.property("contentHeight") > label.height() + 2
                                            or detail.property("contentHeight") > detail.height() + 2):
                                        print("Welcome card title missing or duplicated",width,height,language,name,file=sys.stderr)
                                        app.exit(6)
                                        return
                        if page == 2:
                            selector=window.findChild(QQuickItem,"languages")
                            keyboard=window.findChild(QQuickItem,"layouts")
                            time_zone=window.findChild(QQuickItem,"timeZone")
                            back=window.findChild(QQuickItem,"backButton")
                            if selector.isVisible() or keyboard.isVisible() or not time_zone.isVisible() or back.isVisible():
                                print("Installation must start with time zone only",file=sys.stderr); app.exit(6); return
                            QMetaObject.invokeMethod(window,"back",Qt.ConnectionType.DirectConnection)
                            if window.property("pageNo") != 2:
                                print("Installation returned to Welcome",file=sys.stderr); app.exit(6); return
                        if page == 4:
                            # Allow the translated reveal-button text and the
                            # wrapped instructions to finish their layout pass.
                            settled = QEventLoop()
                            QTimer.singleShot(50, settled.quit)
                            settled.exec()
                            def item(name):
                                return window.findChild(QQuickItem, name)
                            form = item("accountForm")
                            if (not form or not form.isVisible() or form.width() <= 0
                                    or abs(form.width() - min(440, form.parentItem().width())) > 2
                                    or abs(form.x()) > 2):
                                print("Account form is not responsive", width, height, language, file=sys.stderr)
                                app.exit(7)
                                return
                            for name in ("accountIntro", "full", "user", "host", "passwordInstructions",
                                         "passwordRow", "passwordStrength", "repeatPasswordRow"):
                                field = item(name)
                                if (not field or not field.isVisible() or field.height() <= 0
                                        or abs(field.x()) > 2 or abs(field.width() - form.width()) > 2):
                                    print("Account control is misaligned", width, height, language, name, file=sys.stderr)
                                    app.exit(7)
                                    return
                            for row_name, field_name, button_name in (("passwordRow", "pass", "showPass"),
                                                                     ("repeatPasswordRow", "repeatPass", "showRepeat")):
                                row, field, button = map(item, (row_name, field_name, button_name))
                                if (not field or not button or not field.isVisible() or not button.isVisible()
                                        or min(field.width(), button.width(), field.height(), button.height()) <= 0
                                        or abs(field.x()) > 2 or field.x() + field.width() > button.x() + 2
                                        or abs(button.x() + button.width() - row.width()) > 2):
                                    print("Password field and reveal button are cramped or clipped",
                                          width, height, language, field_name,
                                          [(x.objectName(), x.x(), x.width(), x.height()) for x in (row, field, button) if x],
                                          file=sys.stderr)
                                    app.exit(7)
                                    return
                        if window.property("heading")!=props["catalog"][language][86 if page==8 else 13 if page==2 else page]:
                            app.exit(2)
                            return
            try:
                window.setProperty("pageNo",4)
                app.processEvents()
                password=window.findChild(QQuickItem,"pass")
                password.forceActiveFocus()
                app.processEvents()
                if not password.hasActiveFocus() or not window.property("protectedInputs"):
                    raise RuntimeError("password input unavailable or unmasked")
                window.setProperty("pageNo",5)
                app.processEvents()
                if window.findChild(QQuickItem,"drives").property("currentIndex")!=-1:
                    raise RuntimeError("automatic selection")
                QMetaObject.invokeMethod(window,"next",Qt.ConnectionType.DirectConnection)
                if window.property("pageNo")!=5 or controller.process.state()!=QProcess.ProcessState.NotRunning:
                    raise RuntimeError("Consent bypass")
                def field(name):
                    return window.findChild(QQuickItem, name)
                def set_text(name, text):
                    field(name).setProperty("text", text)
                    app.processEvents()
                def require(condition, message):
                    if not condition:
                        raise RuntimeError(message)

                window.setProperty("pageNo", 4)
                set_text("full", "Example")
                set_text("host", "TuxOS")
                require(field("host").property("text") == "tuxos", "host case")
                for lang in range(len(LANGUAGES)):
                    window.setProperty("lang", lang)
                    words = props["catalog"][lang]
                    set_text("user", "Root")
                    require(field("userHint").property("text") == words[64], "reserved user")
                    set_text("user", "Example")
                    require(field("user").property("text") == "example", "username case")
                    for sample, reason in [("x7Js!9z", 76), ("abcabcab", 74), ("12345678", 75)]:
                        set_text("pass", sample)
                        require(field("passwordHint").property("text") == words[reason], "password rule")
                    set_text("pass", "x7Js!9zR")
                    require(not field("passwordHint").property("text"), "valid eight-character password")
                    set_text("repeatPass", "x7Js!9zr")
                    require(field("repeatHint").property("text") == words[68], "password mismatch")
                    set_text("repeatPass", "x7Js!9zR")
                    require(field("repeatHint").property("text") == words[83], "password match")
                    for button in ("showPass", "showRepeat"):
                        require(field(button).property("text") == words[61], "show label")
                        field(button).setProperty("checked", True)
                        app.processEvents()
                        require(not window.property("protectedInputs") and
                                field(button).property("text") == words[62], "reveal")
                        window.setProperty("pageNo", 3)
                        app.processEvents()
                        require(window.property("protectedInputs"), "mask after page change")
                        require(not field("nextButton").isEnabled(), "no target selected")
                        window.setProperty("pageNo", 4)
                set_text("pass", "")
                set_text("repeatPass", "")
                combo=window.findChild(QObject,"layouts")
                window.setProperty("pageNo",0)
                window.setProperty("manual",False)
                for regionIndex, layout in enumerate(REGIONS.values()):
                    QMetaObject.invokeMethod(window,"selectVariant",Qt.ConnectionType.DirectConnection,
                                             Q_ARG("QVariant",regionIndex))
                    app.processEvents()
                    if combo.property("currentText") != layout or window.property("pageNo") != 0 or window.property("applyingLanguage"):
                        raise RuntimeError("first-page language selection did not suggest the correct keyboard")
                for key in ("ch","ch(fr)"):
                    QMetaObject.invokeMethod(window,"selectLayout",Qt.ConnectionType.DirectConnection,
                                             Q_ARG("QVariant",LAYOUTS.index(key)))
                    for lang in range(8):
                        QMetaObject.invokeMethod(window,"selectLanguage",Qt.ConnectionType.DirectConnection,
                                                 Q_ARG("QVariant",lang))
                        app.processEvents()
                        if combo.property("currentText") != key:
                            raise RuntimeError("manual layout was lost")
            except Exception as e:
                print(e,file=sys.stderr)
                app.exit(3)
                return
            app.exit(0)
        QTimer.singleShot(150,check)
    return app.exec()

zones=sorted(zoneinfo.available_timezones())
if __name__=="__main__": sys.exit(launch())

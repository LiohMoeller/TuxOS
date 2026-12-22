import sys, os, json, subprocess, zoneinfo
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from model import CATALOG_COLUMNS, LANGUAGES, REGIONS, LAYOUTS, validate, account_errors
from PyQt6.QtCore import QMetaObject, Q_ARG, Qt, QObject, pyqtSlot, pyqtSignal, QLocale, QProcess, QUrl, QTimer
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon
from PyQt6.QtQuick import QQuickItem
from PyQt6.QtQml import QQmlApplicationEngine

class Controller(QObject):
    unmounted=pyqtSignal(bool)
    confirming=pyqtSignal()
    stage=pyqtSignal(int)
    result=pyqtSignal(bool,str)
    def __init__(self):
        super().__init__()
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
            import dbus
            from dbus.lowlevel import SignalMessage
            for k,v in (("Use","true"),("LayoutList",layout.split("(")[0]),("VariantList","fr" if "(" in layout else "")):
                subprocess.run(["kwriteconfig6","--file","kxkbrc","--group","Layout","--key",k,v],check=True)
            bus=dbus.SessionBus()
            bus.send_message(SignalMessage("/Layouts","org.kde.keyboard","reloadConfig"))
            bus.flush()
            return True
        except Exception: return False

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
    app.setApplicationName("TuxOS Installer")
    app.setDesktopFileName("install")
    app.setWindowIcon(QIcon.fromTheme("tuxos"))
    engine=QQmlApplicationEngine()
    controller=Controller()
    locale=QLocale.system().name()
    initial=next((i for i,key in enumerate(("de","en","fr","it","es","nl","pt","ja")) if locale.startswith(key)),1)
    local=Path("/etc/localtime").resolve().as_posix().split("/zoneinfo/")[-1]
    password_icons = all(not QIcon.fromTheme(icon).pixmap(22, 22).isNull() for icon in ("password-show-on", "password-show-off"))
    props=dict(bridge=controller, passwordIcons=password_icons, languages=LANGUAGES, regions=list(REGIONS), keyboards=LAYOUTS,
        mapping=list(REGIONS.values()),times=zones, initialLanguage=initial,initialRegion=locale,
        initialZone=local if local in zones else "UTC",catalog=[x.split("|") for x in (HERE/"strings").read_text().splitlines()])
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
        window=engine.rootObjects()[0]
        def check():
            for width,height in [(640,450),(800,560),(1280,720),(1920,1080),(1920,1200)]:
                window.resize(width,height)
                for language in range(8):
                    window.setProperty("lang",language)
                    for page in range(8):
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
                            selector=window.findChild(QQuickItem,"languages")
                            for name, word in (("liveShutdown",85),("liveRestart",27),("nextButton",25)):
                                button=window.findChild(QQuickItem,name)
                                if not button or not button.isVisible() or button.property("text") != props["catalog"][language][word]:
                                    print("Live welcome action missing",width,height,language,name,file=sys.stderr)
                                    app.exit(6)
                                    return
                            if not features or not selector or features.height() <= 0 or features.width() > selector.width() + 2 or features.y() - selector.y() - selector.height() < 12:
                                print("Welcome features overlap language selector",width,height,language,file=sys.stderr)
                                app.exit(5)
                                return
                        if window.property("heading")!=props["catalog"][language][page]:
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

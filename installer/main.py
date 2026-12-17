import sys, os, json, subprocess, zoneinfo
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from model import CATALOG_COLUMNS, LANGUAGES, REGIONS, LAYOUTS, validate
from PyQt6.QtCore import QMetaObject, Q_ARG, Qt, QObject, pyqtSlot, pyqtSignal, QLocale, QProcess, QUrl, QTimer
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon
from PyQt6.QtQuick import QQuickItem
from PyQt6.QtQml import QQmlApplicationEngine

class Controller(QObject):
    stage=pyqtSignal(int)
    result=pyqtSignal(bool,str)
    def __init__(self):
        super().__init__()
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
        try: return max(1,pwquality.PWQSettings().check(password,None,None))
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
    props=dict(bridge=controller, languages=LANGUAGES, regions=list(REGIONS), keyboards=LAYOUTS,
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
                approve=window.findChild(QQuickItem,"erase")
                if approve.property("checked") or window.findChild(QQuickItem,"drives").property("currentIndex")!=-1:
                    raise RuntimeError("automatic selection")
                QMetaObject.invokeMethod(window,"next",Qt.ConnectionType.DirectConnection)
                if window.property("pageNo")!=5 or controller.process.state()!=QProcess.ProcessState.NotRunning:
                    raise RuntimeError("Consent bypass")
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

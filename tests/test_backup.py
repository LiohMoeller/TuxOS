"""Test native Restic storage without touching actual user files or credentials."""
import importlib.util
import os
from pathlib import Path
import shutil
import socket
import ssl
import subprocess
import time
import urllib.request
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("backupctl", Path(__file__).resolve().parents[1] / "backup-kcm/backupctl.py")
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)

class Backend(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name).resolve()
        self.home = root / "home"
        self.home.mkdir()
        env=patch.dict(os.environ,{"HOME":str(self.home),"XDG_CACHE_HOME":str(self.home/".cache")})
        env.start();self.addCleanup(env.stop)
        self.repo = root / "repo"
        self.repo.mkdir()
        for obj, val in {"HOME":self.home, "ROOT":self.home/".config/tuxos-backup", "RECOVERY":self.home/"TuxOS-Recovered",
                         "RCLONE":os.environ.get("TEST_RCLONE",b.RCLONE)}.items():
            p = patch.object(b,obj,val); p.start(); self.addCleanup(p.stop)
        p=patch.object(b,"public_status",return_value={"configured":True}); p.start();self.addCleanup(p.stop)

    def test_paths(self):
        self.assertEqual(b.dav_url("https://cloud.example.org/install","a b"),"https://cloud.example.org/install/remote.php/dav/files/a%20b/")
        for url in ("http://example.org","https://u:p@example.org","https://example.org/?q=1","https://example.org/remote.php/dav/files/x"):
            with self.assertRaises(b.Error): b.dav_url(url,"user")
        for bad in ("/a/../b","relative","/a//b","/a/","/a\x00b"):
            with self.assertRaises(b.Error): b.snapshot_path(bad)
        for bad in ("/",str(self.home),str(self.home.parent)):
            with self.assertRaises(b.Error): b.configure_data({"kind":"local","local":bad,"password":"disposable-test-only"})

    def test_mode_and_secrets(self):
        b.write("config.json",{"password":"disposable-test-only"})
        self.assertEqual(b.ROOT.stat().st_mode & 0o777,0o700)
        self.assertEqual((b.ROOT/"config.json").stat().st_mode & 0o777,0o600)
        with b.lock():
            with self.assertRaisesRegex(b.Error,"busy"): b.lock()
        self.assertEqual(b.pattern("/a[*?]"),r"/a\[\*\?\]")

    def test_webdav_config(self):
        if not shutil.which(b.RCLONE): self.skipTest("rclone not installed")
        config=b.configure_data({"kind":"nextcloud","server":"https://example.org/cloud","username":"test user","token":"disposable-token","folder":"TuxOS-Backup","password":"disposable-test-only"})
        self.assertNotEqual(config["token"],"disposable-token")
        repo,env=b.repo_environment(config)
        self.assertEqual(repo,"rclone:tuxos:TuxOS-Backup")
        self.assertEqual(env["RCLONE_CONFIG_TUXOS_URL"],"https://example.org/cloud/remote.php/dav/files/test%20user/")
        self.assertEqual(env["RCLONE_CONFIG_TUXOS_VENDOR"],"other")
        self.assertNotIn("disposable-token",str(env))

    def test_real_roundtrip(self):
        restic=os.environ.get("TEST_RESTIC") or shutil.which(b.RESTIC)
        if not restic: self.skipTest("restic not installed")
        with patch.object(b,"RESTIC",restic),patch.object(b,"set_schedule"):
            data={"kind":"local","mode":"new","local":str(self.repo),"password":"disposable-test-only"}
            b.configure(data)
            f=self.home/"Documents/example [*?].txt"
            f.parent.mkdir()
            f.write_text("first version")
            (self.home/".cache").mkdir(exist_ok=True)
            (self.home/".cache"/"not-backed-up").write_text("excluded")
            b.save_backup()
            original=b.snapshots()["snapshots"][0]["id"]
            f.write_text("second version")
            b.save_backup()
            self.assertEqual(len(b.snapshots()["snapshots"]),2)
            entries=b.listing({"id":original,"path":str(f.parent)})["entries"]
            self.assertEqual(entries,[{"path":str(f),"name":f.name,"directory":False}])
            result=b.restore({"id":original,"path":str(f)})
            restored=Path(result["target"])/str(f).lstrip("/")
            self.assertEqual(restored.read_text(),"first version")
            self.assertEqual(f.read_text(),"second version")
            whole=Path(b.restore({"id":original,"path":"/"})["target"])
            self.assertEqual((whole/str(f).lstrip("/")).read_text(),"first version")
            self.assertFalse((whole/str(b.ROOT).lstrip("/")).exists())
            self.assertFalse((whole/str(self.home/".cache").lstrip("/")).exists())
            self.assertNotEqual(whole,Path(result["target"]))
            b.configure(dict(data,mode="existing"))
            self.assertEqual(len(b.snapshots()["snapshots"]),2)
            with self.assertRaises(b.Error):
                b.configure(dict(data,mode="existing",password="wrong-test-password"))
            self.assertEqual(len(b.snapshots()["snapshots"]),2)

    @unittest.skipUnless(os.environ.get("TUXOS_TEST_WEBDAV"), "TLS WebDAV integration enabled in CI")
    def test_webdav_roundtrip(self):
        restic=os.environ.get("TEST_RESTIC") or shutil.which(b.RESTIC)
        self.assertTrue(restic and shutil.which(b.RCLONE))
        server_root=self.repo/"remote.php/dav/files/test"
        server_root.mkdir(parents=True)
        key=self.repo.parent/"localhost.key"
        cert=self.repo.parent/"localhost.crt"
        subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes",
                        "-keyout",str(key),"-out",str(cert),"-days","1",
                        "-subj","/CN=localhost","-addext","subjectAltName=DNS:localhost,IP:127.0.0.1"],
                       check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        log=self.repo.parent/"test-webdav.log"
        logfile=log.open("w")
        self.addCleanup(logfile.close)
        server=subprocess.Popen([b.RCLONE,"serve","webdav",str(self.repo),"--addr",f"127.0.0.1:{port}",
                                 "--cert",str(cert),"--key",str(key),"--user","test","--pass","disposable-webdav-token","-vv"],
                                stdout=logfile,stderr=logfile)
        def stop():
            server.terminate()
            server.wait(timeout=15)
        self.addCleanup(stop)
        url=f"https://127.0.0.1:{port}"
        context=ssl.create_default_context(cafile=str(cert))
        for _ in range(50):
            try:
                urllib.request.urlopen(url,context=context,timeout=1)
                break
            except urllib.error.HTTPError as exc:
                if exc.code==401: break
                raise
            except OSError: time.sleep(.1)
        else: self.fail("Disposable TLS WebDAV server did not start")
        with patch.object(b,"RESTIC",restic),patch.dict(os.environ,{"SSL_CERT_FILE":str(cert),"NO_PROXY":"127.0.0.1,localhost","no_proxy":"127.0.0.1,localhost","PATH":str(Path(b.RCLONE).parent)+":"+os.environ["PATH"]}):
            data={"kind":"nextcloud","server":url,"username":"test","token":"disposable-webdav-token",
                  "folder":"TuxOS-Backup","password":"disposable-test-only","mode":"new"}
            try:
                b.configure(data)
            except b.Error:
                # This is a disposable loopback test server only. Never print
                # output or credentials from real user repositories.
                print(log.read_text(errors="replace")[-5000:],flush=True)
                raise
            file=self.home/"document.txt"
            file.write_text("encrypted remote backup")
            b.save_backup()
            snapshot=b.snapshots()["snapshots"][0]["id"]
            restored=Path(b.restore({"id":snapshot,"path":str(file)})["target"])/str(file).lstrip("/")
            self.assertEqual(restored.read_text(),"encrypted remote backup")

if __name__ == "__main__":
    unittest.main()

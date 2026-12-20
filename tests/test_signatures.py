import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase


class Media(TestCase):
    def test_signature_fingerprint_and_payload(self):
        with TemporaryDirectory() as name:
            temp=Path(name)
            media=temp/"dist"
            media.mkdir()
            key=temp/"ephemeral"
            cert=media/"test.pem"
            def ssl(*args):
                return subprocess.check_output(["openssl",*args],stderr=subprocess.DEVNULL)
            ssl("req","-new","-x509","-newkey","rsa:2048","-nodes","-days","1","-subj",
                "/CN=Ephemeral","-keyout",key,"-out",cert)
            fp=hashlib.sha256(ssl("x509","-in",cert,"-outform","DER")).hexdigest()
            version="20261216000000"
            (media/"build.json").write_text(json.dumps(dict(version=version,architecture="amd64",
                                                         suite="sid",commit="test")))
            for file in ("packages.tsv","package-origins.tsv","update.fingerprint","commit.txt","changes.txt"):
                (media/file).write_text("test\n")
            iso=media/f"TuxOS-{version}.iso"
            iso.write_bytes(b"test payload")
            manifest=media/"SHA256SUMS"
            manifest.write_text("".join(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.name+"\n"
                                        for p in media.iterdir()))
            sig=media/"SHA256SUMS.sig"
            ssl("dgst","-sha256","-sign",key,"-out",sig,manifest)
            def check(fingerprint=fp):
                return subprocess.run(["tools/verify-media",media,fingerprint],capture_output=True).returncode
            self.assertEqual(check(),0)
            self.assertNotEqual(check("00"*32),0)
            iso.write_bytes(b"damaged")
            self.assertNotEqual(check(),0)
            iso.write_bytes(b"test payload")
            sig.write_bytes(b"broken")
            self.assertNotEqual(check(),0)
            sig.unlink()
            self.assertNotEqual(check(),0)

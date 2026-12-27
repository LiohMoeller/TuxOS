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
            legacy=media/f"TuxOS-{version}.iso"
            modern=media/f"TuxOS-{version[:8]}-{version[8:]}.iso"
            manifest=media/"SHA256SUMS"
            sig=media/"SHA256SUMS.sig"
            def sign():
                manifest.write_text("".join(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.name+"\n"
                                            for p in media.iterdir() if p not in (manifest, sig)))
                ssl("dgst","-sha256","-sign",key,"-out",sig,manifest)
            def verify(fingerprint=fp):
                return subprocess.run(["tools/verify-media",media,fingerprint],capture_output=True,text=True)
            for iso in (legacy, modern):
                with self.subTest(iso=iso.name):
                    iso.write_bytes(b"test payload")
                    sign()
                    result=verify()
                    self.assertEqual(result.returncode,0,result.stderr)
                    self.assertEqual(result.stdout.splitlines()[-1],iso.name)
                    self.assertNotEqual(verify("00"*32).returncode,0)
                    iso.write_bytes(b"damaged")
                    self.assertNotEqual(verify().returncode,0)
                    iso.write_bytes(b"test payload")
                    sig.write_bytes(b"broken")
                    self.assertNotEqual(verify().returncode,0)
                    sig.unlink()
                    self.assertNotEqual(verify().returncode,0)
                    iso.unlink()
            # A valid signature must not allow ambiguous or mismatched media.
            for extra in ((legacy,modern), (media/"TuxOS-20261216-000001.iso",),
                          (media/"TuxOS-202612-16000000.iso",)):
                for iso in extra:
                    iso.write_bytes(b"test payload")
                sign()
                self.assertNotEqual(verify().returncode,0)
                for iso in extra:
                    iso.unlink()

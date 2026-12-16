"""Test the real request boundary with no device and no subprocess access."""
import importlib.machinery
import importlib.util
import os
from pathlib import Path
import secrets
import sys
import tempfile
from unittest import TestCase, mock

from installer import model

loader=importlib.machinery.SourceFileLoader("helper","installer/backend")
helper=importlib.util.module_from_spec(importlib.util.spec_from_loader("helper",loader))
with mock.patch.dict(sys.modules,{"model":model}),mock.patch.object(sys,"path",sys.path.copy()):
    loader.exec_module(helper)


class Boundary(TestCase):
    def setUp(self):
        self.request=dict(user="testuser",host="tuxos",name="QA",password=secrets.token_urlsafe(20),
                          region="fr_CH",layout="ch(fr)",zone="Europe/Zurich",disk="arbitrary",erase=True)
        ctx=tempfile.TemporaryDirectory()
        self.addCleanup(ctx.cleanup)
        self.work=Path(ctx.name)
        blocked=mock.patch.object(helper,"run",side_effect=AssertionError("must never run"))
        self.calls=blocked.start()
        self.addCleanup(blocked.stop)

    def test_no_consent(self):
        for flag in (False,1,"yes",None):
            with self.subTest(erase=flag),self.assertRaises(ValueError):
                helper.install(dict(self.request,erase=flag),[],"",self.work)
        self.calls.assert_not_called()

    def test_invalid_input_before_any_command(self):
        for field,val in [("user","root"),("host","--help"),("layout","../"),("password",""),("zone","/tmp")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                helper.install(dict(self.request,**{field:val}),[],"",self.work)
        self.calls.assert_not_called()

    def test_absent_medium(self):
        with mock.patch.object(helper,"MEDIA",self.work),self.assertRaises(ValueError):
            list(helper.disks([]))
        self.calls.assert_not_called()

    def test_french_swiss_settings(self):
        for path in ["etc/default","etc/xdg"]:
            (self.work/path).mkdir(parents=True)
        helper.settings(self.work,self.request)
        etc=self.work/"etc"
        self.assertEqual((etc/"locale.conf").read_text(),"LANG=fr_CH.UTF-8\n")
        self.assertEqual(os.readlink(etc/"localtime"),"/usr/share/zoneinfo/Europe/Zurich")
        values=dict(line.split("=",1) for line in (etc/"default/keyboard").read_text().splitlines())
        self.assertEqual((values["XKBLAYOUT"],values["XKBVARIANT"]),('"ch"','"fr"'))
        self.assertNotIn(self.request["password"],"".join(f.read_text() for f in etc.rglob("*") if f.is_file() and not f.is_symlink()))

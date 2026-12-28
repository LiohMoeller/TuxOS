import contextlib
import os
from pathlib import Path
import stat
import tempfile
from unittest import TestCase, mock
from installer import wifi
from installer.model import validate
from installer.confirmation import presentation

UID = "12345678-1234-1234-1234-123456789abc"
SSID = b"Fixture network"
KEYFILE = (f"[connection]\nid=Fixture network\nuuid={UID}\ntype=wifi\n"
           "[wifi]\nmode=infrastructure\nssid=Fixture network\n"
           "[wifi-security]\nkey-mgmt=wpa-psk\npsk=fixture-only-123\n"
           "[ipv4]\nmethod=disabled\n[ipv6]\nmethod=link-local\n[proxy]\n").encode()


class Profile(TestCase):
    def check(self, data=KEYFILE, uuid=UID, ssid=SSID, security="wpa-psk"):
        wifi.check_keyfile(data, uuid, ssid, security)

    def test_personal_open_and_owe(self):
        self.check()
        self.check(KEYFILE.replace(b"wpa-psk", b"sae"), security="sae")
        self.check(KEYFILE.replace(b"wpa-psk", b"owe").replace(b"psk=fixture-only-123\n", b""),
                   security="owe")
        self.check(KEYFILE.replace(b"[wifi-security]\nkey-mgmt=wpa-psk\npsk=fixture-only-123\n", b""),
                   security="")

    def test_never_copy_other_or_unsupported_profile(self):
        for data in (KEYFILE.replace(b"ssid=Fixture network", b"ssid=Other"),
                     KEYFILE.replace(UID.encode(), b"98765432-1234-1234-1234-123456789abc"),
                     KEYFILE.replace(b"type=wifi", b"type=vpn"),
                     KEYFILE.replace(b"mode=infrastructure", b"mode=ap"),
                     KEYFILE.replace(b"type=wifi", b"type=wifi\npermissions=user:live:;"),
                     KEYFILE.replace(b"type=wifi", b"type=wifi\nsecondaries=other;"),
                     KEYFILE.replace(b"key-mgmt=wpa-psk", b"key-mgmt=wpa-eap"),
                     KEYFILE.replace(b"psk=fixture-only-123", b"psk-flags=1"),
                     KEYFILE.replace(b"psk=fixture-only-123", b"psk-flags=2\npsk=fixture-only-123"),
                     KEYFILE.replace(b"psk=fixture-only-123", b"psk-flags=4\npsk=fixture-only-123"),
                     KEYFILE.replace(b"psk=fixture-only-123", b""),
                     KEYFILE + b"[802-1x]\nprivate-key=/home/live/private.pem\n",
                     KEYFILE + b"[vpn-secrets]\npassword=fixture-only-123\n",
                     KEYFILE + b"pac-url=file:///home/live/test.pac\n",
                     KEYFILE + b"[wifi]\nssid=Other\n",
                     KEYFILE.replace(b"ssid=Fixture network", b"ssid=Other\nssid=Fixture network"),
                     KEYFILE.replace(b"ssid=Fixture network", b"ssid=65;66;"),
                     KEYFILE.replace(b"method=disabled", b"method=manual\naddress1=192.0.2.2/24"),
                     KEYFILE + b"\0", b"", KEYFILE + b"#" * wifi.MAX_PROFILE):
            with self.subTest(length=len(data)), self.assertRaises(Exception):
                self.check(data)
        with self.assertRaises(Exception):
            self.check(uuid="98765432-1234-1234-1234-123456789abc")

    def test_active_selection_dbus_without_secret_access(self):
        from types import SimpleNamespace
        manager = "/org/freedesktop/NetworkManager"
        active, setting = manager+"/ActiveConnection/1", manager+"/Settings/1"
        manager_prop = {"ActiveConnections":[active]}
        active_prop = {"State":2,"Type":"802-11-wireless","Vpn":False,"Connection":setting,"Uuid":UID}
        setting_prop = {"Unsaved":False,"Flags":0,
                        "Filename":"/etc/NetworkManager/system-connections/Fixture.nmconnection"}
        settings = {"connection":{"uuid":UID,"type":"802-11-wireless","permissions":[]},
                    "802-11-wireless":{"mode":"infrastructure","ssid":SSID},
                    "802-11-wireless-security":{"key-mgmt":"wpa-psk","psk-flags":0}}
        objects = {manager:mock.Mock(GetAll=mock.Mock(return_value=manager_prop)),
                   active:mock.Mock(GetAll=mock.Mock(return_value=active_prop)),
                   setting:mock.Mock(GetAll=mock.Mock(return_value=setting_prop),
                                    GetSettings=mock.Mock(return_value=settings))}
        bus = mock.Mock()
        bus.get_object.side_effect = lambda name,path,**kw: objects[path]
        with mock.patch.dict("sys.modules", {"dbus":SimpleNamespace(SystemBus=lambda:bus)}):
            self.assertEqual(wifi.active_settings(),(UID,"Fixture.nmconnection",SSID,"wpa-psk"))
            for obj,key,bad in [(active_prop,"State",1),(active_prop,"Vpn",True),
                                (setting_prop,"Unsaved",True),(setting_prop,"Flags",1),
                                (setting_prop,"Filename","/run/NetworkManager/system-connections/Fixture.nmconnection"),
                                (settings["connection"],"permissions",["user:live:"]),
                                (settings["802-11-wireless-security"],"psk-flags",1),
                                (settings["802-11-wireless-security"],"key-mgmt","wpa-eap"),
                                (manager_prop,"ActiveConnections",[active,active])]:
                prior=obj[key]
                obj[key]=bad
                with self.assertRaises(ValueError):
                    wifi.active_settings()
                obj[key]=prior
        objects[setting].GetSecrets.assert_not_called()

    def test_snapshot_none_without_logging(self):
        with mock.patch.object(wifi, "active_settings", side_effect=RuntimeError("fixture-only-123")), \
                mock.patch("builtins.print") as printed:
            self.assertIsNone(wifi.current_profile())
        printed.assert_not_called()

    def test_skip_changed_network_without_touching_target(self):
        approved = wifi.Profile(UID, KEYFILE)
        with mock.patch.object(wifi, "current_profile", return_value=wifi.Profile(UID, KEYFILE+b"# change")), \
                mock.patch.object(wifi, "protected_directory") as opened:
            self.assertFalse(wifi.install_profile(Path("/not-a-target"), approved))
            self.assertFalse(wifi.install_profile(Path("/not-a-target"), None))
        opened.assert_not_called()


class Files(TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.directory = self.root / wifi.DIRECTORY
        self.directory.mkdir(parents=True, mode=0o700)
        self.profile = self.directory / "fixture.nmconnection"
        self.profile.write_bytes(KEYFILE)
        self.profile.chmod(0o600)
        self.owner = os.getuid()

    def test_root_only_file_validation(self):
        with wifi.protected_directory(self.root, owner=self.owner) as directory:
            self.assertEqual(wifi.secure_read(directory,self.profile.name,owner=self.owner),KEYFILE)
            self.profile.chmod(0o644)
            with self.assertRaises(ValueError):
                wifi.secure_read(directory,self.profile.name,owner=self.owner)
            self.profile.chmod(0o600)
            other = self.directory/"linked.nmconnection"
            other.symlink_to(self.profile)
            with self.assertRaises(OSError):
                wifi.secure_read(directory,other.name,owner=self.owner)
            other.unlink()
            os.link(self.profile,other)
            with self.assertRaises(ValueError):
                wifi.secure_read(directory,self.profile.name,owner=self.owner)
            other.unlink()
            os.mkfifo(other)
            with self.assertRaises(ValueError):
                wifi.secure_read(directory,other.name,owner=self.owner)
            other.unlink()
            self.profile.write_bytes(b"x" * (wifi.MAX_PROFILE+1))
            with self.assertRaises(ValueError):
                wifi.secure_read(directory,self.profile.name,owner=self.owner)

    def test_directory_symlink_and_writable_parent_rejected(self):
        self.directory.chmod(0o777)
        with self.assertRaises(ValueError), wifi.protected_directory(self.root, owner=self.owner):
            pass
        self.directory.chmod(0o700)
        separate = self.root/"outside"
        self.directory.rename(separate)
        self.directory.symlink_to(separate, target_is_directory=True)
        with self.assertRaises(OSError), wifi.protected_directory(self.root, owner=self.owner):
            pass

    def test_exclusive_install_mode_and_no_extra_profiles(self):
        approved = wifi.Profile(UID, KEYFILE)
        native_open = wifi.protected_directory
        @contextlib.contextmanager
        def fake_root_owner(root, **kw):
            with native_open(root, owner=self.owner, **kw) as directory:
                yield directory
        dest = self.directory / ("tuxos-live-wifi-"+UID+".nmconnection")
        with mock.patch.object(wifi, "current_profile", return_value=approved), \
                mock.patch.object(wifi, "protected_directory", side_effect=fake_root_owner), \
                mock.patch.object(wifi.os, "fchown") as chown:
            self.assertTrue(wifi.install_profile(self.root,approved))
            chown.assert_called_once()
            self.assertEqual(chown.call_args.args[1:],(0,0))
            self.assertEqual(stat.S_IMODE(dest.stat().st_mode),0o600)
            self.assertEqual(dest.read_bytes(),KEYFILE)
            self.assertFalse(wifi.install_profile(self.root,approved))
            self.assertEqual(dest.read_bytes(),KEYFILE)
        self.assertEqual(set(self.directory.iterdir()),{dest,self.profile})


class Consent(TestCase):
    def test_default_off_strict_boolean(self):
        request = dict(disk="fixture",region="en_US",layout="us",zone="UTC",
                       user="astronaut",name="Astronaut",host="tuxos",password="fixture1",erase=True)
        validate(request,{"UTC"})
        for flag in (False,True):
            validate(dict(request,copyWifi=flag),{"UTC"})
        for flag in (0,1,"true",None,{}):
            with self.assertRaises(ValueError):
                validate(dict(request,copyWifi=flag),{"UTC"})

    def test_trusted_confirmation_has_only_localized_public_text(self):
        disk={"path":"/dev/vda","size":64*2**30}
        for lang in range(8):
            self.assertNotIn("wifi",presentation(disk,lang))
            approved = presentation(disk,lang,wifi="available")
            skipped = presentation(disk,lang,wifi="unavailable")
            self.assertTrue(approved["wifi"])
            self.assertNotEqual(approved["wifi"],skipped["wifi"])
            self.assertNotIn("fixture-only",str(approved))
            self.assertEqual(set(approved),{"target","warning","erase","cancel","wifi"})

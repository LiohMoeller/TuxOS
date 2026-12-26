"""Device presentation policy tests; no host storage is modified."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location("device_hints",Path(__file__).resolve().parents[1]/"config/device_hints.py")
hints=importlib.util.module_from_spec(spec)
spec.loader.exec_module(hints)


class DeviceHints(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.disk=self.base/"sda"
        self.disk.mkdir()
        self.parts=[]
        roles=["TUXOS_ESP","tuxos-20261226100000","verity-20261226100000","_empty","_empty","TUXOS_ROOT","TUXOS_HOME"]
        for i,name in enumerate(roles,1):
            part=self.mkdir(self.disk/f"sda{i}")
            (part/"partition").write_text(str(i))
            (part/"uevent").write_text("PARTNAME="+name+"\n")
            self.parts.append(part)
        self.mapping=self.mkdir(self.base/"dm-0")
        (self.mkdir(self.mapping/"dm")/"name").write_text("tuxos-usr")
        slaves=self.mkdir(self.mapping/"slaves")
        for part in self.parts[1:3]:
            (slaves/part.name).symlink_to(part)
        self.mounted={"/":self.parts[5],"/home":self.parts[6],"/efi":self.parts[0],"/usr":self.mapping}

    def mkdir(self,p):
        p.mkdir()
        return p

    def test_only_running_disk_and_mapping(self):
        other=self.mkdir(self.base/"sdb")
        foreign=self.mkdir(other/"sdb6")
        (foreign/"partition").write_text("6")
        (foreign/"uevent").write_text("PARTNAME=TUXOS_ROOT\n")
        extra=self.mkdir(self.disk/"sda8")
        (extra/"partition").write_text("8")
        (extra/"uevent").write_text("PARTNAME=DATA\n")
        with patch.object(hints,"mounted_device",side_effect=self.mounted.__getitem__):
            self.assertEqual(hints.owned_devices(),set(self.parts+[self.mapping]))
            self.assertNotIn(foreign,hints.owned_devices())
            self.assertNotIn(extra,hints.owned_devices())

    def test_inconsistent_mount_identity_is_not_hidden(self):
        self.mounted["/home"]=self.parts[0]
        with patch.object(hints,"mounted_device",side_effect=self.mounted.__getitem__):
            self.assertEqual(hints.owned_devices(),set())

    def test_non_homed_mapper_not_hidden(self):
        dm=self.mkdir(self.base/"dm-1")
        (self.mkdir(dm/"dm")/"name").write_text("private-data")
        self.assertFalse(hints.is_homed(dm))

    def test_mapper_must_match_actual_homed_loop_user(self):
        dm=self.mkdir(self.base/"dm-1")
        (self.mkdir(dm/"dm")/"name").write_text("home-astronaut")
        loop=self.mkdir(self.base/"loop3")
        slaves=self.mkdir(dm/"slaves")
        (slaves/"loop3").symlink_to(loop)
        with patch.object(hints,"home_loop_name",return_value="astronaut"):
            self.assertTrue(hints.is_homed(dm))
        with patch.object(hints,"home_loop_name",return_value="cosmonaut"):
            self.assertFalse(hints.is_homed(dm))
        with patch.object(hints,"home_loop_name",return_value=None):
            self.assertFalse(hints.is_homed(dm))


if __name__ == "__main__":
    unittest.main()

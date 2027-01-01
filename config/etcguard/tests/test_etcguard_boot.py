import unittest
from etcguard_boot import context,replacement_allowed

A='20270101000000';B='20270102000000';C='20270103000000';HA='a'*64;HB='b'*64;HC='c'*64
def line(slot,digest):return f'root=/dev/tuxos-root rw tuxos.slot={slot} tuxos.hash={digest}'
def bls(slot,digest):return f'title TuxOS\nversion {slot}\nlinux /EFI/TuxOS/tuxos_{slot}.linux\ninitrd /EFI/TuxOS/tuxos_{slot}.initrd\noptions {line(slot,digest)}\n'
def entries(a=A,ha=HA,b=B,hb=HB):return {f'tuxos_{a}.conf':bls(a,ha),f'tuxos_{b}+3-0.conf':bls(b,hb)}
class BootTests(unittest.TestCase):
    def test_actual_pair(self):
        boot=context(line(B,HB),B,entries())
        self.assertTrue(replacement_allowed({'image':A,'hash':HA},A,boot))
    def test_unknown_legacy(self):
        boot=context(line(B,HB),B,entries())
        self.assertFalse(replacement_allowed(None,A,boot))
    def test_other_legacy_slot(self):
        boot=context(line(B,HB),B,entries(C,HC))
        self.assertFalse(replacement_allowed({'image':A,'hash':HA},A,boot))
    def test_hash_changed(self):
        boot=context(line(B,HB),B,entries(A,HC))
        self.assertFalse(replacement_allowed({'image':A,'hash':HA},A,boot))
    def test_rollback(self):
        boot=context(line(A,HA),A,entries())
        self.assertTrue(replacement_allowed({'image':B,'hash':HB},B,boot))
    def test_same_version(self):
        boot=context(line(A,HA),A,entries())
        self.assertFalse(replacement_allowed({'image':A,'hash':HA},A,boot))
    def test_duplicate_cmdline(self):
        with self.assertRaises(ValueError):context(line(A,HA)+' tuxos.slot='+B,A,entries())
    def test_unknown_current(self):
        with self.assertRaises(ValueError):context(line(C,HC),C,entries())
    def test_wrong_manifest(self):
        with self.assertRaises(ValueError):context(line(A,HA),B,entries())
    def test_duplicate_entry(self):
        e=entries();e[f'tuxos_{A}+1-2.conf']=bls(A,HA)
        with self.assertRaises(ValueError):context(line(A,HA),A,e)
    def test_three_versions(self):
        e=entries();e[f'tuxos_{C}.conf']=bls(C,HC)
        with self.assertRaises(ValueError):context(line(A,HA),A,e)
    def test_boot_entry_wrong_linux(self):
        e=entries();e[f'tuxos_{A}.conf']=bls(A,HA).replace(f'tuxos_{A}.linux',f'tuxos_{B}.linux')
        with self.assertRaises(ValueError):context(line(A,HA),A,e)
if __name__=='__main__':unittest.main()

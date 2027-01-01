import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from conffile_policy import File
from etcguard_transaction import migrate

uid=os.getuid();gid=os.getgid();p='/etc/demo/old.conf';q='/etc/demo/new.conf'
def manifest(image,files,declared=None):
    entries={};blobs={}
    for path,data in files.items():
        h=hashlib.sha256(data).hexdigest();entries[path]={'sha256':h,'mode':0o644,'uid':uid,'gid':gid};blobs[h]=data
    return ({'schema':1,'image':image,'entries':entries,'directories':{'/etc/demo':{'mode':0o755,'uid':uid,'gid':gid}},'declared':sorted(declared or files)},blobs)
class TransactionTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.root=Path(self.t.name);(self.root/'etc').mkdir();self.state=self.root/'state';self.a=manifest('a',{p:b'old'});self.b=manifest('b',{p:b'updated',q:b'new'});self.fp=self.root/p[1:];self.fq=self.root/q[1:]
    def run_m(self,m,allow=True,after=None):return migrate(self.root,self.state,*m,allow_updates=allow,uid=uid,gid=gid,after_apply=after)
    def initial(self):self.fp.parent.mkdir();self.fp.write_bytes(b'old');self.fp.chmod(0o644);self.run_m(self.a)
    def test_bootstrap(self):self.assertEqual(self.run_m(self.a)['status'],'bootstrap-preserve');self.assertFalse(self.fp.exists())
    def test_same_version(self):self.initial();self.assertEqual(self.run_m(self.a)['status'],'unchanged')
    def test_same_version_does_not_access_payload(self):
        self.initial();self.assertEqual(self.run_m((self.a[0],{}))["status"],"unchanged")
    def test_update(self):self.initial();self.run_m(self.b);self.assertEqual(self.fp.read_bytes(),b'updated');self.assertEqual(self.fq.read_bytes(),b'new');self.assertEqual(self.run_m(self.b)['status'],'unchanged')
    def test_custom(self):self.initial();self.fp.write_bytes(b'custom');self.run_m(self.b);self.assertEqual(self.fp.read_bytes(),b'custom');self.assertEqual(self.fq.read_bytes(),b'new')
    def test_deliberately_removed(self):self.initial();self.fp.unlink();self.run_m(self.b);self.assertFalse(self.fp.exists());self.assertEqual(self.fq.read_bytes(),b'new')
    def test_legacy_guard(self):self.initial();self.run_m(self.b,False);self.assertEqual(self.fp.read_bytes(),b'old');self.assertEqual(self.fq.read_bytes(),b'new')
    def test_rollback(self):self.initial();self.run_m(self.b);self.run_m(self.a);self.assertEqual(self.fp.read_bytes(),b'old');self.assertEqual(self.fq.read_bytes(),b'new')
    def test_removed_after_returning_version(self):
        self.initial();self.run_m(self.b);self.fq.unlink();self.run_m(self.a);self.run_m(self.b);self.assertFalse(self.fq.exists())
    def test_crash_after_write(self):
        self.initial()
        def crash(path,result):raise RuntimeError('simulated interruption')
        with self.assertRaises(RuntimeError):self.run_m(self.b,after=crash)
        self.run_m(self.b);self.assertEqual(self.fp.read_bytes(),b'updated');self.assertEqual(self.fq.read_bytes(),b'new')
    def test_boot_rollback_after_crash(self):
        self.initial()
        def crash(path,result):
            if path==p:raise RuntimeError('simulated interruption')
        with self.assertRaises(RuntimeError):self.run_m(self.b,after=crash)
        self.assertEqual(self.fp.read_bytes(),b'updated');self.assertEqual(self.run_m(self.a)['status'],'rolled-back-interrupted');self.assertEqual(self.fp.read_bytes(),b'old')
    def test_user_removes_created_file_after_interruption(self):
        self.initial()
        def crash(path,result):
            if path==q:raise RuntimeError('simulated interruption')
        with self.assertRaises(RuntimeError):self.run_m(self.b,after=crash)
        self.fq.unlink();self.run_m(self.b);self.assertFalse(self.fq.exists())
    def test_bad_payload(self):
        self.initial();m,b=self.b;b=dict(b);b.clear()
        with self.assertRaises(ValueError):self.run_m((m,b))
        self.assertEqual(self.fp.read_bytes(),b'old')
    def test_unrelated_pending(self):
        self.initial()
        def crash(path,result):raise RuntimeError('simulated interruption')
        with self.assertRaises(RuntimeError):self.run_m(self.b,after=crash)
        with self.assertRaises(ValueError):self.run_m(manifest('c',{p:b'c'}))
    def test_prior_nonmanaged(self):
        self.run_m(manifest('a',{},[q]));self.run_m(manifest('b',{q:b'new'}));self.assertFalse(self.fq.exists())
if __name__=='__main__':unittest.main()

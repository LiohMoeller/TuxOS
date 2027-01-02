"""Verify native opt-in policy and missing-only /etc restoration in isolation."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SSHDefaultsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "etc").mkdir()
        rules = self.root / "usr/lib/tmpfiles.d"
        rules.mkdir(parents=True)
        shutil.copyfile(ROOT / "config/ssh/tuxos-ssh.conf", rules / "tuxos-ssh.conf")
        self.files = {}
        for raw in (rules / "tuxos-ssh.conf").read_text().splitlines():
            if not raw.startswith("C "):
                continue
            _, path, mode, user, group, age, source = raw.split()
            assert (mode,user,group,age)==("-","-","-","-")
            src = self.root / source[1:]
            dst = self.root / path[1:]
            src.parent.mkdir(parents=True, exist_ok=True)
            src.write_bytes((source + "\n").encode())
            src.chmod(0o644)
            self.files[dst] = src

    def repair(self):
        subprocess.run(["systemd-tmpfiles", "--root="+str(self.root),
                        "--create", "tuxos-ssh.conf"], check=True)

    def test_missing_stock_files_restored(self):
        self.repair()
        self.assertEqual(len(self.files),5)
        for dst, src in self.files.items():
            self.assertEqual(dst.read_bytes(),src.read_bytes())
            self.assertEqual(dst.stat().st_mode & 0o777,0o644)
        self.assertEqual(list((self.root/"etc/ssh").glob("ssh_host_*")),[])

    def test_custom_and_empty_preserved(self):
        self.repair()
        for n, dst in enumerate(self.files):
            data = b"" if n%2 else b"# custom\n"
            dst.write_bytes(data)
            dst.chmod(0o600)
        before = {dst: (dst.read_bytes(),dst.stat().st_mode,dst.stat().st_ino)
                  for dst in self.files}
        self.repair()
        for dst, expected in before.items():
            self.assertEqual((dst.read_bytes(),dst.stat().st_mode,dst.stat().st_ino),expected)

    def test_existing_symlink_preserved(self):
        self.repair()
        dst = self.root/"etc/ssh/sshd_config"
        target = self.root/"etc/ssh/custom"
        target.write_bytes(b"custom")
        dst.unlink()
        dst.symlink_to("custom")
        self.repair()
        self.assertTrue(dst.is_symlink())
        self.assertEqual(os.readlink(dst),"custom")
        self.assertEqual(target.read_bytes(),b"custom")

    def test_effective_policy_dump_case_and_strict_values(self):
        # Run the exact image-build and native VM policy loops. OpenSSH 10.7
        # emits canonical keyword case; previous releases emit lowercase.
        policy = (ROOT/"config/ssh/00-tuxos.conf").read_text().splitlines()
        dump = self.root/"sshd-dump"
        for filename in ("config/desktop", "tests/update"):
            source = (ROOT/filename).read_text().splitlines()
            start = next(n for n,line in enumerate(source)
                         if line.lstrip().startswith("for setting in 'usepam yes'"))
            end = next(n for n in range(start+1,len(source))
                       if source[n].strip()=="done")
            guard = "\n".join(source[start:end+1])
            guard = guard.replace("/run/qa-sshd-config", '"$1"')
            code = 'auth=$(cat "$1")\n'+guard
            cases = [(policy, True), ([line.lower() for line in policy], True)]
            for n,line in enumerate(policy):
                key,value = line.split()
                wrong = "no" if value=="yes" else "yes" if value=="no" else "any"
                cases.append((policy[:n]+[key+" "+wrong]+policy[n+1:],False))
                cases.append((policy[:n]+policy[n+1:],False))
                cases.append((policy[:n]+[line+" extra"]+policy[n+1:],False))
            for lines,expected in cases:
                with self.subTest(filename=filename,lines=lines,accepted=expected):
                    dump.write_text("\n".join(lines)+"\n")
                    result = subprocess.run(["bash","-eu","-c",code,"policy",str(dump)],
                                            capture_output=True,text=True)
                    self.assertEqual(result.returncode==0,expected,result.stderr)

    def test_default_off_key_only_and_native_gate(self):
        policy = (ROOT/"config/ssh/00-tuxos.conf").read_text().splitlines()
        self.assertEqual(policy, ["UsePAM yes","PermitRootLogin no","PasswordAuthentication no",
                                  "KbdInteractiveAuthentication no","PubkeyAuthentication yes",
                                  "AuthenticationMethods publickey"])
        service=(ROOT/"config/ssh/10-tuxos.conf").read_text()
        self.assertIn("ExecStartPre=/usr/bin/ssh-keygen -A\nExecStartPre=/usr/sbin/sshd -t",service)
        preset=(ROOT/"config/ssh/01-tuxos.preset").read_text().splitlines()
        self.assertEqual(preset,["disable ssh.service","disable ssh.socket","disable sshd-keygen.service"])
        desktop=(ROOT/"config/desktop").read_text()
        self.assertIn("systemctl disable ssh.service ssh.socket sshd-keygen.service",desktop)
        self.assertIn("rm -f /etc/ssh/ssh_host_* ",desktop)
        self.assertIn("md5sum -c -",desktop)
        self.assertIn("sshd -G",desktop)
        packages=(ROOT/"mkosi.conf").read_text().split("Packages=\n",1)[1].split()
        self.assertTrue({"openssh-client","openssh-server"} <= set(packages))
        for marker in ("SSH_NATIVE_MANUAL","SSH_OTA_PRESERVED"):
            self.assertIn("QA_"+marker,(ROOT/"tests/update").read_text())
            self.assertIn('wait_for("'+marker+'"',(ROOT/"tests/boot.py").read_text())
        self.assertIn("QA_LIVE_SSH_DEFAULT_OFF",(ROOT/"installer/probe").read_text())
        self.assertIn("QA_SSH_DEFAULT_OFF",(ROOT/"tests/installed").read_text())


if __name__ == "__main__":
    unittest.main()

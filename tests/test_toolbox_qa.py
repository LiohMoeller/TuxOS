"""The native Toolbx QA must fail closed on each actual CLI stage."""
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase


class ToolbxNativeQaTests(TestCase):
    def test_exact_debian_marker_and_every_command_failure(self):
        source = Path("tests/update").read_text()
        start = source.index("            toolbox run --container qa-sid test -f /run/.toolboxenv")
        end = source.index("            echo QA_TOOLBOX_NATIVE_APT_OK", start)
        stage = source[start:end + len("            echo QA_TOOLBOX_NATIVE_APT_OK")]
        with TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "grep").symlink_to(shutil.which("grep"))
            fake_id = path / "id"
            fake_id.write_text("#!/bin/sh\n" 'test "$1" = -u; printf "60130\\n"\n')
            fake_id.chmod(0o700)
            # Only model CLI status/output; QEMU exercises the real commands.
            mock = path / "toolbox"
            mock.write_text("""#!/bin/sh
set -eu
test "$1 $2 $3" = "run --container qa-sid"
shift 3
case "$1" in
  test) test "$*" = "test -f /run/.toolboxenv"; step=marker ;;
  sh) test "$2" = -ec; case "$3" in *"= 60130;"*) :;; *) exit 91;; esac; step=user ;;
  sudo)
    test "$2 $3" = "-n apt-get"
    step=$4
    ;;
  hello) step=hello ;;
  *) exit 90 ;;
esac
if test "$step" = hello; then printf 'Hello, world!\\n'; fi
test "${FAIL_STEP:-}" != "$step"
""")
            mock.chmod(0o700)
            env = dict(os.environ, PATH=str(path))
            result = subprocess.run(["/bin/sh", "-ec", stage], env=env,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("QA_TOOLBOX_NATIVE_APT_OK", result.stdout)
            for step in ("marker", "user", "update", "install", "hello"):
                with self.subTest(step=step):
                    result = subprocess.run(["/bin/sh", "-ec", stage],
                                            env=dict(env, FAIL_STEP=step),
                                            capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertNotIn("QA_TOOLBOX_NATIVE_APT_OK", result.stdout)
            # The wrongly assumed newer marker must never satisfy this gate.
            wrong = stage.replace("/run/.toolboxenv", "/run/.toolbxenv")
            result = subprocess.run(["/bin/sh", "-ec", wrong], env=env,
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("QA_TOOLBOX_ENTERED", result.stdout)

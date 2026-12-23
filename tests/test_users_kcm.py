import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path
from unittest import TestCase

class UsersKCM(TestCase):
    def test_legacy_module_scope_and_metadata(self):
        rule = Path("scripts/disable-legacy-users-kcm").read_text()
        self.assertIn("dpkg-divert", rule)
        self.assertIn("/plasma/kcms/systemsettings/kcm_users.so", rule)
        self.assertIn("/usr/share/applications/kcm_users.desktop", rule)
        self.assertNotIn("kcm_tuxos_users", rule)
        metadata = json.loads(Path("users-kcm/kcm_tuxos_users.json").read_text())["KPlugin"]
        for lang in ("de", "es", "fr", "it", "ja", "nl", "pt_BR"):
            self.assertTrue(metadata[f"Name[{lang}]"])
            self.assertTrue(metadata[f"Description[{lang}]"])
    def test_translations_complete(self):
        qml = Path("users-kcm/ui/main.qml").read_text()
        messages = set(re.findall(r'\btr\("([^"]+)"\)', qml))
        for lang in ("de", "es", "fr", "it", "ja", "nl", "pt_BR"):
            po = (Path("users-kcm/po") / lang / "kcm_tuxos_users.po").read_text()
            self.assertEqual(messages, set(re.findall(r'^msgid "(.+)"$', po, re.M)))
    def test_secure_backend(self):
        code = Path("users-kcm/users.cpp").read_text()
        self.assertIn('QStringLiteral("storage"),QStringLiteral("luks")', code)
        self.assertIn('sd_bus_message_sensitive(raw)', code)
        self.assertIn('sd_bus_message_set_allow_interactive_authorization', code)
        self.assertNotIn("pkexec", code)
        self.assertNotIn("useradd", code)
        self.assertNotIn("setProcessEnvironment", code)
        self.assertIn('!u.value(QStringLiteral("own")).toBool()', code)

    @unittest.skipUnless(shutil.which("node"), "requires Node.js for Polkit JS harness")
    def test_homed_admin_identity(self):
        rules = Path("config/homed-admin.rules").read_text()
        # Do not grant permission directly, only choose the administrator
        # who is still challenged by the unchanged upstream action policy.
        self.assertNotIn("addRule(", rules)
        self.assertNotIn("polkit.Result.YES", rules)
        script = """
const assert = require("node:assert/strict");
let admin;
const polkit = {addAdminRule: f => admin=f};
""" + rules + """
const prefix = "org.freedesktop.home1.";
const check = (id, group, user="astronaut") =>
    admin({id}, {user, isInGroup: g => group && g === "sudo"});
for (const name of ["create-home", "remove-home", "passwd-home", "update-home", "update-home-by-owner"]) {
    assert.deepEqual(check(prefix+name, true), ["unix-user:astronaut"]);
    assert.equal(check(prefix+name, false), undefined);
    assert.deepEqual(check(prefix+name, true, "anotheradmin"), ["unix-user:anotheradmin"]);
}
for (const name of ["manage-signing-keys", "activate-home", "resize-home", "authenticate-home"]) {
    assert.equal(check(prefix+name, true), undefined);
}
assert.equal(check("org.freedesktop.policykit.exec", true), undefined);
"""
        subprocess.run(["node", "-e", script], check=True)
        self.assertIn("40-tuxos-homed-admin.rules", Path("scripts/configure").read_text())

import json
import re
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

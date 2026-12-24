import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("apt_guard", Path(__file__).resolve().parents[1]/"config/apt-guard.py")
guard=importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)

class Guard(unittest.TestCase):
    def test_mutating_commands_blocked(self):
        for name in ("apt","apt-get"):
            for cmd in ("install","reinstall","remove","purge","autoremove","autopurge",
                        "update","upgrade","full-upgrade","dist-upgrade","build-dep","satisfy","dselect-upgrade"):
                for args in ([cmd,"curl"],["-q",cmd,"curl"],["--assume-yes",cmd,"curl"],["-o","APT::Get::Assume-Yes=true",cmd,"curl"]):
                    self.assertFalse(guard.permitted(name,args),(name,args))
        self.assertFalse(guard.permitted("apt",["unknown-command"]))
        self.assertFalse(guard.permitted("apt",["--","install","curl"]))

    def test_queries_allowed(self):
        for args in ([],["--help"],["--version"],["list","--installed"],["--installed","list"],
                     ["-qq","search","curl"],["show","curl"],["depends","curl"],["download","curl"]):
            self.assertTrue(guard.permitted("apt",args),args)
        for args in (["check"],["download","curl"],["changelog","curl"],["indextargets"]):
            self.assertTrue(guard.permitted("apt-get",args),args)

    def test_languages(self):
        for locale,lang in (("de_CH.UTF-8","de"),("en_GB.UTF-8","en"),("fr_CH.UTF-8","fr"),
                            ("it_IT.UTF-8","it"),("es_ES.UTF-8","es"),("nl_NL.UTF-8","nl"),
                            ("pt_BR.UTF-8","pt"),("ja_JP.UTF-8","ja"),("C.UTF-8","en")):
            self.assertEqual(guard.language({"LANG":locale}),lang)
            self.assertIn("Discover",guard.MESSAGES[lang])
            self.assertIn("Tuxupdate",guard.MESSAGES[lang])
        self.assertEqual(guard.language({"LANGUAGE":"xx:de_CH:en","LANG":"en_US.UTF-8"}),"de")

    def test_no_exec_on_mutation(self):
        with patch.object(guard.sys,"argv",["/usr/bin/apt-get","install","curl"]), patch.object(guard.os,"execv") as execute,patch("builtins.print"):
            self.assertEqual(guard.main(),100)
            execute.assert_not_called()
        with patch.object(guard.sys,"argv",["/usr/bin/apt","list","--installed"]), patch.object(guard.os,"execv") as execute:
            guard.main()
            execute.assert_called_once_with("/usr/lib/tuxos/debian-apt/apt",["apt","list","--installed"])

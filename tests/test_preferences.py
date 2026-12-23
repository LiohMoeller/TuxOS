"""Welcome state is temporary and contains only regional preferences."""
import tempfile
from pathlib import Path
import unittest
from installer.preferences import clean_preferences, read_state, save_state, matches_session, welcome_start_page

class Preferences(unittest.TestCase):
    def setUp(self):
        self.prefs=dict(region="de_CH",language=0,layout="ch",zone="Europe/Zurich")

    def test_pending_and_completed_state(self):
        with tempfile.TemporaryDirectory() as d:
            state=Path(d)/"state"/"preferences.json"
            save_state(state,dict(self.prefs,password="never stored"),pending=True)
            self.assertNotIn("password",state.read_text())
            self.assertEqual(read_state(state),dict(self.prefs,pending=True,done=False))
            save_state(state,read_state(state),done=True)
            self.assertEqual(read_state(state),dict(self.prefs,pending=False,done=True))
            state.write_text('{"language":99}')
            self.assertEqual(read_state(state),{})

    def test_only_supported_choices(self):
        for key,value in (("region","C; command"),("layout","unknown"),("zone","x"),
                          ("language",True),("language",8)):
            with self.subTest(key=key),self.assertRaises(ValueError):
                clean_preferences(dict(self.prefs,**{key:value}))

    def test_session_locale_and_translation_both_match(self):
        self.assertTrue(matches_session("de_CH","de","de_CH",0))
        self.assertTrue(matches_session("en_US","","en_US",1))
        self.assertFalse(matches_session("en_US","de","de_CH",0))
        self.assertFalse(matches_session("de_CH","en_US","de_CH",0))
        self.assertFalse(matches_session("de_DE","de","de_CH",0))
        self.assertFalse(matches_session("pt_BR","pt_PT","pt_BR",6))


    def test_welcome_resume_and_manual_reopen(self):
        self.assertEqual(welcome_start_page({}, True, "de_CH", "de"), 0)
        done = dict(self.prefs, done=True)
        self.assertEqual(welcome_start_page(done, False, "de_CH", "de"), 8)
        self.assertEqual(welcome_start_page(done, False, "en_US", ""), 1)
        pending = dict(self.prefs, pending=True)
        self.assertEqual(welcome_start_page(pending, True, "de_CH", "de"), 8)
        self.assertEqual(welcome_start_page(pending, True, "en_US", ""), 1)

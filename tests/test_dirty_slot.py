"""Unit controls for the native dirty-slot test fixture and evidence parser."""
import contextlib
import copy
import io
import json
import pathlib
import runpy
import unittest

fixture = runpy.run_path(str(pathlib.Path(__file__).with_name("dirty-slot.py")))
VERSION = "20261229123456"
SENDER = ":1.102"
SERVICE = fixture["SERVICE"]


def describe(**changes):
    value = {"version": VERSION, "installed": True, "partial": True,
             "protected": False, "pending": False, "incomplete": False, "obsolete": False}
    value.update(changes)
    return value


def trace():
    messages = []

    def call(member, sig, args, response_sig, result, interface="Target"):
        ident = len(messages) + 1
        messages.extend([
            {"type": "method_call", "interface": f"{SERVICE}.{interface}", "member": member,
             "sender": SENDER, "cookie": ident, "payload": {"type": sig, "data": args}},
            {"type": "method_return", "destination": SENDER, "reply_cookie": ident,
             "payload": {"type": response_sig, "data": result}},
        ])

    call("CheckNew", "", [], "s", [VERSION])
    call("Describe", "st", [VERSION, 1], "s", [json.dumps(describe())])
    call("ListJobs", "", [], "a(tsuo)", [[]], "Manager")
    call("Vacuum", "", [], "uu", [1, 0])
    call("CheckNew", "", [], "s", [VERSION])
    call("Acquire", "st", [VERSION, 0], "sto", [VERSION, 6, "/job/acquire"])
    call("Install", "st", [VERSION, 0], "sto", [VERSION, 7, "/job/install"])
    return messages


class DirtySlotTest(unittest.TestCase):
    def verify(self, messages):
        with contextlib.redirect_stdout(io.StringIO()):
            fixture["verify_trace"](messages, VERSION)

    def test_gate_only_exact_payload(self):
        gate = fixture["gate_path"]
        self.assertTrue(gate(f"/tuxos_{VERSION}.usr.raw", VERSION))
        for path in ("/SHA256SUMS", "/SHA256SUMS.gpg", f"/tuxos_{VERSION}.verity.raw",
                     f"/tuxos_{VERSION}.usr.raw.xz", "/tuxos_20260101000000.usr.raw"):
            self.assertFalse(gate(path, VERSION), path)

    def test_partial_state(self):
        partial = fixture["partial"]
        self.assertTrue(partial(describe(), VERSION))
        for changes in ({"protected": True}, {"installed": False}, {"partial": False},
                        {"partial": "true"}, {"pending": True}, {"incomplete": True},
                        {"obsolete": True}, {"version": "other"}):
            self.assertFalse(partial(describe(**changes), VERSION), changes)
        complete = fixture["complete"]
        self.assertTrue(complete(describe(partial=False, protected=True), VERSION, True))
        self.assertTrue(complete(describe(partial=False), VERSION, False))
        self.assertFalse(complete(describe(), VERSION, False))

    def test_guard_and_retry_trace(self):
        self.verify(trace())

    def test_reject_wrong_candidate_busy_duplicate_failed_or_missing_steps(self):
        good = trace()
        cases = []
        for reply_index, data in ((1, ["wrong"]), (3, [json.dumps(describe(protected=True))]),
                                  (5, [[[9, "update", 0, "/job/busy"]]]),
                                  (7, [0, 0]), (9, ["wrong"]), (11, ["wrong", 6, "/job/acquire"])):
            bad = copy.deepcopy(good)
            bad[reply_index]["payload"]["data"] = data
            cases.append(bad)
        bad = copy.deepcopy(good)
        bad[7]["type"] = "error"
        cases.append(bad)
        bad = copy.deepcopy(good)
        bad[10]["payload"]["data"][0] = "wrong"
        cases.append(bad)
        bad = copy.deepcopy(good)
        bad[12]["sender"] = ":1.500"
        cases.append(bad)
        cases.append(good[:6] + copy.deepcopy(good[6:8]) + good[6:])
        cases.append(good[:4] + good[6:])
        cases.append(good[:-2])
        for bad in cases:
            with self.subTest(trace=bad), self.assertRaises(AssertionError):
                self.verify(bad)


if __name__ == "__main__":
    unittest.main()

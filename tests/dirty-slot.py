#!/usr/bin/env python3
"""Disposable native sysupdate interruption fixture; never in the installed OS."""
import functools
import http.server
import json
import pathlib
import re
import sys
import threading
import urllib.parse

SERVICE = "org.freedesktop.sysupdate1"
TARGET = SERVICE + ".Target"
MANAGER = SERVICE + ".Manager"
MUTATING_JOBS = {"acquire", "install", "update", "vacuum"}


def partial(state, version):
    return (state.get("version") == version and state.get("installed") is True
            and state.get("partial") is True
            and all(state.get(k) is False for k in ("protected", "pending", "incomplete", "obsolete")))


def complete(state, version, protected):
    return (state.get("version") == version and state.get("installed") is True
            and state.get("protected") is protected
            and all(state.get(k) is False for k in ("partial", "pending", "incomplete", "obsolete")))


def gate_path(path, version):
    return urllib.parse.urlsplit(path).path == f"/tuxos_{version}.usr.raw"


class Gate(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, version, marker, **kwargs):
        self.version = version
        self.marker = marker
        super().__init__(*args, **kwargs)

    def do_GET(self):
        if not gate_path(self.path, self.version):
            return super().do_GET()
        # Stock server sends the unchanged signed payload's true HTTP headers.
        # The native GPT partial mark occurs before this GET; hold its body.
        source = self.send_head()
        assert source is not None
        with source:
            self.wfile.flush()
            self.marker.touch(exist_ok=True)
            threading.Event().wait()


def serve(directory, version, marker):
    assert re.fullmatch(r"[0-9]{14}", version)
    assert (directory / f"tuxos_{version}.usr.raw").is_file()
    assert not marker.exists()
    handler = functools.partial(Gate, directory=str(directory), version=version, marker=marker)
    with http.server.ThreadingHTTPServer(("127.0.0.1", 8080), handler) as server:
        server.serve_forever()


def verify_trace(messages, version):
    calls = [(i, m) for i, m in enumerate(messages) if m.get("type") == "method_call"
             and m.get("interface") in (TARGET, MANAGER)]
    relevant = [(i, m) for i, m in calls if m.get("member") in ("Vacuum", "Acquire", "Install", "Update")]
    assert [m["member"] for _, m in relevant] == ["Vacuum", "Acquire", "Install"], relevant
    vacuum, acquire, install = relevant
    sender = vacuum[1]["sender"]
    assert acquire[1]["sender"] == install[1]["sender"] == sender
    own = [(i, m) for i, m in calls if m.get("sender") == sender]

    def reply(call, sig):
        i, msg = call
        matching = [(j, r) for j, r in enumerate(messages) if j > i
                    and r.get("reply_cookie") == msg["cookie"] and r.get("destination") == sender]
        assert len(matching) == 1, (msg, matching)
        j, response = matching[0]
        assert response["type"] == "method_return" and response["payload"]["type"] == sig, response
        return j, response["payload"]["data"]

    def matching_before(member, lower, upper, sig, condition):
        for call in reversed(own):
            i, msg = call
            if not lower < i < upper or msg.get("member") != member:
                continue
            j, data = reply(call, sig)
            if j < upper and condition(msg["payload"], data):
                return i, j
        raise AssertionError(f"Missing successful {member} guard between {lower} and {upper}")

    # Require the actual successful immediate guards, not merely a log message
    # or an earlier unrelated check on the bus.
    vi, vm = vacuum
    ai, am = acquire
    ii, im = install
    assert vm["payload"] == {"type": "", "data": []}
    vr, freed = reply(vacuum, "uu")
    assert vi < vr < ai and len(freed) == 2
    assert freed == [1, 0], freed
    for call in (acquire, install):
        assert call[1]["payload"] == {"type": "st", "data": [version, 0]}, call
        r, data = reply(call, "sto")
        assert data[0] == version and r > call[0]
        assert call is install or r < ii

    def candidate(payload, data):
        return payload == {"type": "", "data": []} and data == [version]

    def described_partial(payload, data):
        return payload == {"type": "st", "data": [version, 1]} and len(data) == 1 and partial(json.loads(data[0]), version)

    def idle(payload, data):
        return (payload == {"type": "", "data": []} and len(data) == 1
                and all(job[1] not in MUTATING_JOBS for job in data[0]))

    idle_call, _ = matching_before("ListJobs", -1, vi, "a(tsuo)", idle)
    desc_call, _ = matching_before("Describe", -1, idle_call, "s", described_partial)
    matching_before("CheckNew", -1, desc_call, "s", candidate)
    matching_before("CheckNew", vr, ai, "s", candidate)
    print("QA_DIRTY_BUS_GUARDS exact candidate; partial; idle; one Vacuum; exact Acquire/Install")


def main(args):
    mode, *args = args
    if mode == "serve":
        directory, version, marker = args
        serve(pathlib.Path(directory), version, pathlib.Path(marker))
        return
    version, path = args
    if mode == "trace":
        with open(path, encoding="utf-8") as source:
            verify_trace([json.loads(line) for line in source if line.strip()], version)
        return
    state = json.loads(pathlib.Path(path).read_text())
    assert mode in ("partial", "protected", "installed")
    assert (partial(state, version) if mode == "partial"
            else complete(state, version, protected=(mode == "protected"))), state


if __name__ == "__main__":
    main(sys.argv[1:])

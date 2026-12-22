"""Evaluate the exact shipped Polkit rule, including negative cases."""
from pathlib import Path
import shutil
import subprocess
import unittest


class SysupdateRule(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node.js for Polkit JS harness")
    def test_scope(self):
        script = """
const assert = require("node:assert/strict");
let rule;
const polkit = {addRule: f => rule=f, Result:{YES:"yes"}};
""" + Path("config/sysupdate.rules").read_text() + """
function check(action, group=true, cls="host", name="host", version="20261222123456") {
    return rule({id:action, lookup:k => ({class:cls,name,version})[k]},
                {isInGroup:g => group && g==="sudo"});
}
const prefix = "org.freedesktop.sysupdate1.";
for (const action of ["check", "update", "vacuum", "update-to-version"]) {
    assert.equal(check(prefix+action), "yes");
    assert.equal(check(prefix+action,false), undefined);
    assert.equal(check(prefix+action,true,"extension"), undefined);
    assert.equal(check(prefix+action,true,"host","other"), undefined);
    assert.equal(check(prefix+action,true,"component","host"), undefined);
    assert.equal(check(prefix+action,true,"host",""), undefined);
}
for (const version of ["", "latest", "20261222", "20261222123456-extra"])
    assert.equal(check(prefix+"update-to-version",true,"host","host",version),undefined);
for (const action of ["manage-features", "cancel-update", "cancel-update-to-version", "cancel-vacuum", "cancel-check"])
    assert.equal(check(prefix+action), undefined);
assert.equal(check("org.freedesktop.policykit.exec"), undefined);
"""
        subprocess.run(["node", "-e", script], check=True)

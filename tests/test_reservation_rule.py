"""Run the installed rule with an isolated Polkit API and no real disks."""
from pathlib import Path
import shutil
import subprocess
import unittest

class Rule(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"),"requires Node.js for the Polkit JS harness")
    def test_disk_scope(self):
        script = """
const assert = require("node:assert/strict");
let rule, reserved, medium;
const polkit = {
    addRule: f => rule=f,
    Result: { NO:"deny" },
    spawn: args => {
        if (medium && args.join(" ") === "/usr/bin/test -e /run/tuxos-medium-"+medium) return;
        if (args.join(" ") !== "/usr/bin/test -e /run/tuxos-reserved-"+reserved)
            throw Error("unreserved");
    }
};
""" + Path("installer/10-tuxos.rules").read_text() + """
for (const operation of ["filesystem-mount","filesystem-unmount-others","eject-media","power-off-drive"]) {
const check = name => rule({id:"org.freedesktop.udisks2."+operation,
    lookup: key => key==="device" ? "/dev/"+name : ""}, {user:"live"});
for (const [drive,part,other] of [["sda","sda2","sdaa"],["vda","vda1","vdb"],
                                  ["nvme0n1","nvme0n1p10","nvme0n10"],["mmcblk0","mmcblk0p2","mmcblk1"]]) {
    medium=drive;
    assert.equal(check(drive),"deny");
    assert.equal(check(part),"deny");
    assert.equal(check(other),undefined);
    medium=null;
    reserved=drive;
    assert.equal(check(drive),"deny");
    assert.equal(check(part),"deny");
    assert.equal(check(other),undefined);
    reserved=null;
    assert.equal(check(part),undefined);
}
}
"""
        subprocess.run(["node","-e",script],check=True)

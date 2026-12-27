"""Exercise the publication transaction against a local, in-memory GitHub release."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
from unittest import TestCase, mock

from ota import promote as p


class Promotion(TestCase):
    old = "20261222010618"
    new = "20261222080000"

    def put(self, name, data):
        self.assertNotIn(name, self.live)
        self.live[name] = dict(id=len(self.data)+1, name=name, state="uploaded",
                               digest="sha256:" + hashlib.sha256(data).hexdigest())
        self.data[len(self.data)+1] = data

    def manifest(self, version):
        lines = []
        for ext in p.SUFFIXES:
            name = f"tuxos_{version}.{ext}"
            data = name.encode()
            if version == self.old:
                self.put(name, data)
            else:
                (self.ota/name).write_bytes(data)
            lines.append(hashlib.sha256(data).hexdigest() + "  " + name)
        return ("\n".join(lines)+"\n").encode()

    def fetch(self, name, dest=None):
        data = self.data[self.live[name]["id"]]
        if dest is not None:
            dest.write_bytes(data)

    def rename(self, identity, name):
        src, = [k for k, v in self.live.items() if v["id"] == identity]
        self.assertNotIn(name, self.live)
        self.live[name] = dict(self.live.pop(src), name=name)
        self.n += 1
        if self.n == self.lose_response:
            raise RuntimeError("PATCH response lost")

    def run_command(self, args, **kwargs):
        self.assertEqual(args[:5], ["gh", "release", "upload", p.TAG, "--repo"])
        self.assertEqual(args[5], p.REPO)
        for path in map(Path, args[6:]):
            self.put(path.name, path.read_bytes())

    def setUp(self):
        self.enterContext(mock.patch("builtins.print"))
        self.live, self.data, self.n, self.lose_response = {}, {}, 0, None
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.media = self.root/"media"
        self.ota = self.root/"ota"
        self.media.mkdir()
        self.ota.mkdir()
        self.key = self.root/"key"
        self.key.write_bytes(b"trusted")
        self.put("update-key.gpg", b"trusted")
        self.put(p.PAIR[0], self.manifest(self.old))
        self.put(p.PAIR[1], b"old signature")
        self.original = self.live.copy()
        (self.ota/p.PAIR[0]).write_bytes(self.manifest(self.new))
        (self.ota/p.PAIR[1]).write_bytes(b"new signature")
        self.iso = dict(target_commitish="a"*40, assets=[])
        self.iso_name = f"TuxOS-{self.new}.iso"
        for name in [self.iso_name, "SHA256SUMS", "SHA256SUMS.sig"]:
            (self.media/name).write_text(name)
            self.iso["assets"].append(dict(name=name, id=100, state="uploaded",
                                           digest=p.digest(self.media/name)))
        self.enterContext(mock.patch.dict(os.environ, GITHUB_SHA="a"*40))
        self.enterContext(mock.patch.object(p, "api", return_value={"commit": {"sha": "a"*40}}))
        self.enterContext(mock.patch.object(p, "release", return_value=self.iso))
        self.enterContext(mock.patch.object(p, "inventory", side_effect=lambda: self.live.copy()))
        self.enterContext(mock.patch.object(p, "fetch", side_effect=self.fetch))
        self.enterContext(mock.patch.object(p, "rename", side_effect=self.rename))
        self.enterContext(mock.patch.object(subprocess, "run", side_effect=self.run_command))
        self.verify = self.enterContext(mock.patch.object(p, "verify_pair"))

    def publish(self, version=None):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        p.promote(self.media, self.ota, self.key, version or self.new, folder, self.iso_name)

    def test_switch_only_metadata_and_retry(self):
        self.publish()
        for name, item in self.original.items():
            target = self.old + "-" + name if name in p.PAIR else name
            self.assertEqual(self.live[target]["id"], item["id"])
        self.assertEqual(self.verify.call_count, 2)
        for n in p.PAIR:
            self.assertEqual(self.live[n]["digest"], p.digest(self.ota/n))
        snapshot = self.live.copy()
        self.publish()
        self.assertEqual(self.live, snapshot)

    def test_delimited_iso_promotion_matches_verified_asset(self):
        old = self.iso_name
        self.iso_name = f"TuxOS-{self.new[:8]}-{self.new[8:]}.iso"
        (self.media/old).rename(self.media/self.iso_name)
        self.iso["assets"][0]["name"] = self.iso_name
        self.publish()
        self.assertEqual(self.live[p.PAIR[0]]["digest"], p.digest(self.ota/p.PAIR[0]))

    def test_iso_filename_conflicting_with_version_rejected(self):
        self.iso_name = "TuxOS-20261222-080001.iso"
        with self.assertRaisesRegex(RuntimeError, "ISO filename differs"):
            self.publish()
        self.assertEqual(self.live, self.original)

    def test_lost_response_restores_each_boundary(self):
        for step in range(1,5):
            self.n, self.lose_response = 0, step
            with self.subTest(step=step), self.assertRaisesRegex(RuntimeError, "response lost"):
                self.publish()
            for n in p.PAIR:
                self.assertEqual(self.live[n], self.original[n])

    def test_public_signature_failure_restores_pair(self):
        self.verify.side_effect = [None, ValueError("signature")]
        with self.assertRaisesRegex(ValueError, "signature"):
            self.publish()
        for n in p.PAIR:
            self.assertEqual(self.live[n], self.original[n])

    def test_delayed_public_redirect(self):
        def delayed(name, dest=None):
            self.fetch(name, dest)
            if self.n == 4 and name == p.PAIR[0] and sleep.call_count < 35:
                dest.write_bytes(self.data[self.original[name]["id"]])
        with mock.patch.object(p.time, "sleep") as sleep, mock.patch.object(p, "fetch", delayed):
            self.publish()
        self.assertEqual(sleep.call_count, 35)
        self.assertEqual(self.verify.call_count, 2)

    def test_stale_forever_or_unknown_bytes_restore_feed(self):
        for unexpected in (False, True):
            def stale(name, dest=None):
                self.fetch(name, dest)
                if self.n == 4 and name == p.PAIR[1]:
                    dest.write_bytes(b"foreign" if unexpected else self.data[self.original[name]["id"]])
            self.n = 0
            with mock.patch.object(p.time, "sleep") as sleep, mock.patch.object(p, "fetch", stale):
                with self.assertRaisesRegex(RuntimeError, "Unexpected public|did not converge"):
                    self.publish()
            self.assertEqual(sleep.call_count, 0 if unexpected else 60)
            for name in p.PAIR:
                self.assertEqual(self.live[name], self.original[name])

    def test_incomplete_old_release(self):
        del self.live[f"tuxos_{self.old}.linux"]
        with self.assertRaises(KeyError):
            self.publish()
        self.assertEqual(self.n, 0)

    def test_newer_signed_feed_prevents_rollback(self):
        with mock.patch.object(p, "current_version", return_value="20270101010101"):
            with self.assertRaisesRegex(RuntimeError, "downgrade"):
                self.publish()
        self.assertEqual(self.live, self.original)

    def test_wrong_key_or_changed_commit(self):
        self.key.write_bytes(b"unknown")
        with self.assertRaisesRegex(RuntimeError, "Wrong release asset"):
            self.publish()
        self.iso["target_commitish"] = "b"*40
        with self.assertRaisesRegex(RuntimeError, "ISO commit"):
            self.publish()
        self.assertEqual(self.live, self.original)

    def test_payload_collision_preserves_live_pair(self):
        self.put(f"tuxos_{self.new}.usr.raw", b"unrelated")
        with self.assertRaisesRegex(RuntimeError, "Wrong release asset"):
            self.publish()
        self.assertEqual(self.n, 0)

    def test_invalid_source_job_cannot_publish(self):
        for repo, ref, event, job in [(p.REPO, "main", "pull_request", "publish-ota"),
                                      (p.REPO, "topic", "push", "publish-ota"),
                                      (p.REPO, "main", "push", "desktop"),
                                      ("unrelated/repo", "main", "push", "publish-ota")]:
            env = dict(GITHUB_EVENT_NAME=event, GITHUB_JOB=job, GITHUB_REPOSITORY=repo,
                       GITHUB_REF="refs/heads/"+ref, GITHUB_SHA="a"*40)
            with mock.patch.dict(os.environ, env):
                result = subprocess.call(["bash", "ota/promote.sh", "/unused", "/unused"],
                                         stderr=subprocess.DEVNULL)
                self.assertNotEqual(result, 0)


class ImagePair(TestCase):
    def test_match_and_reject_cross_build_files(self):
        import runpy
        compare = runpy.run_path("ota/check-image.py")["compare"]
        version = "20261222080000"
        names = ["live/filesystem.squashfs", "live/filesystem.squashfs.verity",
                 "tuxos.linux", "tuxos.initrd", "tuxos.conf"]
        media = "".join(f"{i:064x}  {name}\n" for i, name in enumerate(names))
        update = "".join(f"{i:064x}  tuxos_{version}.{ext}\n" for i, ext in enumerate(p.SUFFIXES))
        compare(media, update, version)
        for change in (update[66:], update + update, update.replace(version, "20261222080001"),
                       update.replace("0" * 64, "1" * 64)):
            with self.assertRaises(ValueError):
                compare(media, change, version)

    def test_release_notes(self):
        import runpy
        render = runpy.run_path("tools/release-notes")["notes"]
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("TuxOS-20261222080000.iso", "TuxOS-20261222-080000.iso"):
                with self.subTest(name=name):
                    iso = Path(tmp)/name
                    iso.write_bytes(b"fixture")
                    note = render(iso, "iso-amd64-20261222080000", "b"*40, "123")
                    for fragment in ("## Deutsch", "## English", "Tuxupdate", "UKI", "Laufwerk aushängen",
                                     "acht Zeichen", "ISO herunterladen", "Download ISO",
                                     "ota-amd64-bls-v1", p.digest(iso).split(":")[1],
                                     f"/iso-amd64-20261222080000/{name}"):
                        self.assertIn(fragment, note)
                    with self.assertRaisesRegex(ValueError, "Tag does not match"):
                        render(iso, "iso-amd64-20261222080001", "b"*40, "123")
            with self.assertRaisesRegex(ValueError, "Unexpected ISO filename"):
                render(Path(tmp)/"TuxOS-202612-22080000.iso", "iso-amd64-20261222080000", "b"*40, "123")

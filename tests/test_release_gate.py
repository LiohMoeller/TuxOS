"""The publisher must fail before contacting GitHub outside the official main workflow."""
import os
import subprocess
from unittest import TestCase


class ReleaseGate(TestCase):
    def test_wrong_repository_or_branch(self):
        for repo, ref in (("LiohMoeller/Tuxphone", "refs/heads/main"),
                          ("LiohMoeller/TuxOS", "refs/heads/feature")):
            env = dict(os.environ, GITHUB_REPOSITORY=repo, GITHUB_REF=ref,
                       GITHUB_SHA="0"*40)
            result = subprocess.run(["bash", "ota/publish-alpha.sh", "/unused", "/unused"],
                                    env=env, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("official main workflow", result.stderr)

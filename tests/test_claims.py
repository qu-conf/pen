"""Claims against a disposable git remote: the first push wins, one live lease per agent,
lapsed leases free their item, and landing removes nothing it should not."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests import fixture

ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
       "GIT_COMMITTER_EMAIL": "t@t"}


def run(cwd, *args, ok=True):
    r = subprocess.run(args, cwd=cwd, text=True, capture_output=True, env=ENV)
    if ok and r.returncode:
        raise AssertionError(f"{args} failed: {r.stdout}{r.stderr}")
    return r


class ClaimTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        seed = fixture.make(t / "seed")
        run(seed, "git", "init", "-q", "-b", "master")
        run(seed, "git", "add", "-A")
        run(seed, "git", "commit", "-q", "-m", "seed")
        run(t, "git", "clone", "-q", "--bare", str(seed), "remote.git")
        self.a = t / "a"
        self.b = t / "b"
        for c in (self.a, self.b):
            run(t, "git", "clone", "-q", str(t / "remote.git"), c.name)

    def tearDown(self):
        self.tmp.cleanup()

    def pen(self, where, *args, ok=True):
        return run(where, sys.executable, "-m", "pen", *args, ok=ok)

    def test_first_claim_wins(self):
        self.pen(self.a, "claim", "page:blog/two", "--by", "a")
        r = self.pen(self.b, "claim", "page:blog/two", "--by", "b", ok=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not available", r.stdout + r.stderr)

    def test_racing_push_loses(self):
        # b commits its claim before seeing a's (as if both loaded master at once): its push is
        # rejected, the rebase conflicts on the same file, and b is told it lost.
        self.pen(self.a, "claim", "page:blog/two", "--by", "a")
        path = self.b / "claims/page/blog/two.toml"
        path.parent.mkdir(parents=True)
        path.write_text('item = "page:blog/two"\nby = "b"\nat = 2026-12-19T12:00:00Z\n')
        run(self.b, "git", "add", "-A")
        run(self.b, "git", "commit", "-q", "-m", "Claim page:blog/two")
        sys.path.insert(0, str(self.b))
        r = run(self.b, sys.executable, "-c",
                "from pen import cli; cli.push_with_retry('lost the race')", ok=False)
        self.assertIn("lost the race", r.stdout + r.stderr)
        run(self.b, "git", "fetch", "-q")
        shown = run(self.b, "git", "show", "origin/master:claims/page/blog/two.toml").stdout
        self.assertIn('by = "a"', shown)

    def test_holder_can_renew(self):
        self.pen(self.a, "claim", "page:blog/two", "--by", "a")
        r = self.pen(self.a, "claim", "page:blog/two", "--by", "a")
        self.assertIn("renewed", r.stdout)
        r = self.pen(self.b, "claim", "page:blog/two", "--by", "b", ok=False)
        self.assertIn("not available", r.stdout + r.stderr)

    def test_one_live_claim_per_agent(self):
        self.pen(self.a, "claim", "page:blog/two", "--by", "a")
        r = self.pen(self.a, "claim", "source:blog", "--by", "a", ok=False)
        self.assertIn("already holds", r.stdout + r.stderr)

    def test_status_and_todo_show_work_in_progress(self):
        self.pen(self.a, "claim", "page:blog/two", "--by", "a")
        out = self.pen(self.b, "status").stdout
        self.assertIn("live    page:blog/two  a", out)
        todo = self.pen(self.b, "todo").stdout
        self.assertNotIn("page:blog/two", todo)

    def test_done_and_land(self):
        self.pen(self.a, "claim", "page:blog/two", "--by", "a")
        p = self.a / "data/pages/blog/two.toml"
        p.write_text(p.read_text() + "mined = 2026-12-19\nmentions = []\n")
        self.pen(self.a, "done", "page:blog/two")
        run(self.a, "git", "add", "-A")
        run(self.a, "git", "commit", "-q", "-m", "Mine blog/two")
        self.pen(self.a, "land")
        run(self.b, "git", "pull", "-q")
        todo = self.pen(self.b, "todo").stdout
        self.assertNotIn("page:blog/two", todo)
        self.assertFalse((self.b / "claims/page/blog/two.toml").exists())

    def test_lapsed_claim_frees_the_item(self):
        self.pen(self.a, "claim", "page:blog/two", "--by", "a")
        p = self.a / "claims/page/blog/two.toml"
        p.write_text(p.read_text().replace("at = 2", "at = 1"))  # a thousand years ago
        run(self.a, "git", "commit", "-qam", "age the claim")
        run(self.a, "git", "push", "-q", "origin", "HEAD:master")
        self.pen(self.b, "claim", "page:blog/two", "--by", "b")
        self.pen(self.b, "tidy", ok=False)


if __name__ == "__main__":
    unittest.main()

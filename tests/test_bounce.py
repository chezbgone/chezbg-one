"""Exercise the deployment target against a local Git repository."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class BounceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        shutil.copy(ROOT / "Makefile", self.root)
        (self.root / "scripts").mkdir()
        shutil.copy(ROOT / "scripts/bounce.sh", self.root / "scripts")
        self.source = self.root / "source"
        self.public = self.source / "public"
        self.public.mkdir(parents=True)
        self.current = self.root / "static/bounce/current"
        self.git("init", "-q", "-b", "main")
        (self.source / "README.md").write_text("private")
        (self.public / "index.html").write_text("page")
        (self.public / "bounce.js").write_text("script")
        self.commit()

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Test", "-c", "user.email=test@example.org", *args],
            cwd=self.source, text=True,
        ).strip()

    def commit(self):
        self.git("add", ".")
        self.git("commit", "--no-gpg-sign", "-qm", "test")
        return self.git("rev-parse", "HEAD")

    def deploy(self, ref="main", success=True):
        env = dict(os.environ, GIT_CONFIG_COUNT="1",
                   GIT_CONFIG_KEY_0=f"url.{self.source.as_uri()}.insteadOf",
                   GIT_CONFIG_VALUE_0="https://github.com/chezbgone/bounce.git",
                   GIT_ALLOW_PROTOCOL="file")
        result = subprocess.run(
            ["make", "bounce", f"BOUNCE_REF={ref}"], cwd=self.root, env=env,
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode == 0, success, result.stderr)

    def test_update_and_rollback_replace_the_public_tree(self):
        self.deploy()
        first = self.current.readlink()
        self.assertEqual({p.name for p in self.current.iterdir()}, {"index.html", "bounce.js"})
        (self.public / "new.svg").write_text("image")
        self.commit()
        self.deploy()
        self.assertTrue((self.current / "new.svg").is_file())
        self.deploy(first)
        self.assertFalse((self.current / "new.svg").exists())

    def test_failed_fetch_or_invalid_release_preserves_site(self):
        self.deploy()
        first = self.current.resolve()
        self.deploy("missing", success=False)
        (self.public / "bounce.js").write_text("")
        self.commit()
        self.deploy(success=False)
        (self.public / "bounce.js").write_text("script")
        (self.public / "link").symlink_to("../README.md")
        self.commit()
        self.deploy(success=False)
        self.assertEqual(self.current.resolve(), first)
        self.assertEqual((self.current / "bounce.js").read_text(), "script")
        self.assertFalse(list((self.root / "static").glob(".bounce.*")))

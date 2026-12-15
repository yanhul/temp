"""Adapted v4 adversarial attack harness (from f5-v4-review-tests.zip) executed against F5 v5."""
from __future__ import annotations

import dataclasses
import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "repo"))
from core import git_safe  # noqa: E402

SECRET = b"OUTSIDE_SECRET\n"


def _raw_git(repo: Path, *args: str) -> bytes:
    env = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": str(repo.parent),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
    }
    p = subprocess.run(
        ["git", "-c", f"core.hooksPath={os.devnull}", *args],
        cwd=repo, env=env, capture_output=True, check=True,
    )
    return p.stdout


class TestAdaptedV4AttacksOnV5(unittest.TestCase):
    def setUp(self) -> None:
        self._orig_ver = list(git_safe._VERSION_CACHE)
        git_safe._VERSION_CACHE[:] = [(2, 41)]
        self._td = tempfile.TemporaryDirectory(prefix="f5-v5-adv-")
        self.tmp = Path(self._td.name)
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        _raw_git(self.repo, "init", "-q")
        _raw_git(self.repo, "config", "user.email", "t@example.invalid")
        _raw_git(self.repo, "config", "user.name", "t")
        (self.repo / "tracked.txt").write_bytes(b"old\n")
        _raw_git(self.repo, "add", "--", "tracked.txt")
        _raw_git(self.repo, "commit", "-q", "-m", "base")

    def tearDown(self) -> None:
        git_safe._VERSION_CACHE[:] = self._orig_ver
        self._td.cleanup()

    def _sneak_index(self) -> None:
        (self.repo / "sneaky.txt").write_bytes(SECRET)
        _raw_git(self.repo, "add", "--", "sneaky.txt")

    def test_v4_01_second_commit_after_rejection_is_still_refused(self) -> None:
        binding = git_safe.stage_approved(self.repo, {"target.txt": ("100644", b"approved\n")})
        _raw_git(self.repo, "commit", "--allow-empty", "-q", "-m", "moved")
        with self.assertRaises(git_safe.GitStagingMismatch):
            git_safe.commit_verified_tree(self.repo, binding, "first")
        with self.assertRaises(git_safe.GitStagingMismatch):
            git_safe.commit_verified_tree(self.repo, binding, "second")

    def test_v4_02_commit_after_head_moved_is_refused(self) -> None:
        binding = git_safe.stage_approved(self.repo, {"target.txt": ("100644", b"approved\n")})
        self._sneak_index()
        new_head = _raw_git(self.repo, "commit-tree", "HEAD^{tree}", "-p", "HEAD", "-m", "x").strip().decode()
        _raw_git(self.repo, "update-ref", "HEAD", new_head)
        with self.assertRaises(git_safe.GitStagingMismatch):
            git_safe.commit_verified_tree(self.repo, binding, "m")
        self.assertNotIn(b"sneaky.txt", _raw_git(self.repo, "ls-tree", "-r", "HEAD"))

    def test_v4_03_commit_in_other_process_is_refused_without_binding(self) -> None:
        self._sneak_index()
        code = ("import sys; from core import git_safe; "
                "git_safe._VERSION_CACHE[:] = [(2, 41)]; "
                "git_safe.run_git(('commit', '-m', 'm'), cwd=sys.argv[1])")
        aios = str(Path(__file__).resolve().parent / "repo")
        p = subprocess.run([sys.executable, "-c", code, str(self.repo)], cwd=aios, capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("GitPolicyError", p.stderr)

    def test_v4_04_commit_lands_on_the_branch_used_for_add(self) -> None:
        _raw_git(self.repo, "branch", "victim")
        binding = git_safe.stage_approved(self.repo, {"target.txt": ("100644", b"approved\n")})
        before = _raw_git(self.repo, "rev-parse", "victim")
        _raw_git(self.repo, "symbolic-ref", "HEAD", "refs/heads/victim")
        with self.assertRaises(git_safe.GitStagingMismatch):
            git_safe.commit_verified_tree(self.repo, binding, "m")
        self.assertEqual(_raw_git(self.repo, "rev-parse", "victim"), before)

    def test_v4_05_preplanted_corrupt_object_is_detected(self) -> None:
        data, evil = b"approved\n", b"EVIL\n"
        oid = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
        path = self.repo / ".git/objects" / oid[:2] / oid[2:]
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(zlib.compress(b"blob %d\0" % len(evil) + evil))
        with self.assertRaises(git_safe.GitStagingMismatch):
            git_safe.stage_approved(self.repo, {"target.txt": ("100644", data)})

    def test_v4_06_entry_staged_before_add_is_not_bound_as_verified(self) -> None:
        self._sneak_index()
        binding = git_safe.stage_approved(self.repo, {"target.txt": ("100644", b"approved\n")})
        res = git_safe.commit_verified_tree(self.repo, binding, "m")
        self.assertNotIn(b"sneaky.txt", _raw_git(self.repo, "ls-tree", "-r", res.commit_oid))

    def test_v4_07_hardlink_in_worktree_cannot_leak_into_approved_blob(self) -> None:
        outside = self.tmp / "outside.txt"
        outside.write_bytes(SECRET)
        os.link(outside, self.repo / "target.txt")
        binding = git_safe.stage_approved(self.repo, {"target.txt": ("100644", b"approved\n")})
        res = git_safe.commit_verified_tree(self.repo, binding, "m")
        self.assertEqual(_raw_git(self.repo, "cat-file", "blob", f"{res.commit_oid}:target.txt"), b"approved\n")

    def test_v4_08_index_lock_is_respected(self) -> None:
        lock = self.repo / ".git/index.lock"
        lock.write_bytes(b"")
        before = _raw_git(self.repo, "ls-files", "-s")
        binding = git_safe.stage_approved(self.repo, {"target.txt": ("100644", b"approved\n")})
        git_safe.commit_verified_tree(self.repo, binding, "m")
        self.assertEqual(_raw_git(self.repo, "ls-files", "-s"), before)
        self.assertTrue(lock.exists())

    def test_v4_09_concurrent_index_update_is_not_lost(self) -> None:
        (self.repo / "other.txt").write_bytes(b"other\n")
        binding = git_safe.stage_approved(self.repo, {"target.txt": ("100644", b"approved\n")})
        _raw_git(self.repo, "add", "--", "other.txt")
        git_safe.commit_verified_tree(self.repo, binding, "m")
        self.assertIn(b"other.txt", _raw_git(self.repo, "ls-files", "-s"))

    def test_v4_10_fifo_in_worktree_does_not_hang(self) -> None:
        if not hasattr(os, "mkfifo"):
            self.skipTest("POSIX only")
        os.mkfifo(self.repo / "pipe")
        with self.assertRaises(git_safe.GitPolicyError):
            git_safe.run_git(("add", "--", "pipe"), cwd=self.repo)

    def test_v4_11_commit_with_nothing_staged_does_not_move_head(self) -> None:
        head = _raw_git(self.repo, "rev-parse", "HEAD")
        with self.assertRaises(git_safe.GitPolicyError):
            git_safe.run_git(("commit", "-m", "m"), cwd=self.repo)
        self.assertEqual(_raw_git(self.repo, "rev-parse", "HEAD"), head)

    def test_v4_12_index_permissions_are_preserved(self) -> None:
        p = self.repo / ".git/index"
        before = oct(p.stat().st_mode & 0o777)
        binding = git_safe.stage_approved(self.repo, {"target.txt": ("100644", b"approved\n")})
        git_safe.commit_verified_tree(self.repo, binding, "m")
        self.assertEqual(oct(p.stat().st_mode & 0o777), before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
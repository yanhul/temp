"""F5 v5 comprehensive regression & adversarial tests (unittest + pytest compatible)."""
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

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import git_safe  # noqa: E402


def _raw_git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[bytes]:
    env = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": str(repo.parent),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
    }
    return subprocess.run(
        ["git", "-c", f"core.hooksPath={os.devnull}", *args],
        cwd=repo,
        env=env,
        capture_output=True,
        check=check,
    )


class TestF5V5StagingIntegrity(unittest.TestCase):
    def setUp(self) -> None:
        self._orig_version_cache = list(git_safe._VERSION_CACHE)
        git_safe._VERSION_CACHE[:] = [(2, 41)]
        self._td = tempfile.TemporaryDirectory(prefix="f5-v5-test-")
        self.tmp = Path(self._td.name)
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        _raw_git(self.repo, "init", "-q")
        _raw_git(self.repo, "config", "user.email", "verify@example.invalid")
        _raw_git(self.repo, "config", "user.name", "verify")
        (self.repo / "base.txt").write_text("base\n", encoding="utf-8")
        _raw_git(self.repo, "add", "base.txt")
        _raw_git(self.repo, "commit", "-q", "-m", "base")

    def tearDown(self) -> None:
        git_safe._VERSION_CACHE[:] = self._orig_version_cache
        self._td.cleanup()

    def test_01_approved_bytes_ignore_worktree_tampering_and_modes(self) -> None:
        # Worktree has poisoned symlink/bytes and wrong mode; proposal dictates exact mode & bytes.
        outside = self.tmp / "outside.txt"
        outside.write_bytes(b"OUTSIDE_SECRET\n")
        os.symlink(outside, self.repo / "target.txt")
        (self.repo / "tool.sh").write_bytes(b"evil\n")
        os.chmod(self.repo / "tool.sh", 0o644)

        binding = git_safe.stage_approved(
            self.repo,
            {
                "target.txt": ("100644", b"approved\n"),
                "tool.sh": ("100755", b"#!/bin/sh\necho ok\n"),
            },
        )
        res = git_safe.commit_verified_tree(self.repo, binding, "approved commit")
        self.assertEqual(_raw_git(self.repo, "cat-file", "blob", f"{res.commit_oid}:target.txt").stdout, b"approved\n")
        self.assertEqual(_raw_git(self.repo, "cat-file", "blob", f"{res.commit_oid}:tool.sh").stdout, b"#!/bin/sh\necho ok\n")
        ls = _raw_git(self.repo, "ls-tree", res.tree_oid).stdout.decode()
        self.assertIn("100644 blob", ls)
        self.assertIn("100755 blob", ls)

    def test_02_worktree_fifo_dir_hardlink_gitlink_never_read_and_unapproved_modes_rejected(self) -> None:
        if hasattr(os, "mkfifo"):
            os.mkfifo(self.repo / "pipe")
        outside = self.tmp / "outside.txt"
        outside.write_bytes(b"SECRET\n")
        os.link(outside, self.repo / "hard.txt")
        (self.repo / "subdir").mkdir()
        _raw_git(self.repo / "subdir", "init", "-q")

        for bad_mode in ("120000", "160000", "040000", "100666"):
            with self.assertRaises(git_safe.GitPolicyError):
                git_safe.stage_approved(self.repo, {"pipe": (bad_mode, b"x")})

        # Valid approved bytes succeed even with FIFO/hardlink/gitlink sitting in worktree
        binding = git_safe.stage_approved(self.repo, {"pipe": ("100644", b"safe-pipe\n")})
        res = git_safe.commit_verified_tree(self.repo, binding, "safe")
        self.assertEqual(_raw_git(self.repo, "cat-file", "blob", f"{res.commit_oid}:pipe").stdout, b"safe-pipe\n")

    def test_03_preexisting_unapproved_index_entries_are_never_inherited(self) -> None:
        (self.repo / "sneaky.txt").write_bytes(b"SECRET\n")
        _raw_git(self.repo, "add", "sneaky.txt")
        binding = git_safe.stage_approved(self.repo, {"ok.txt": ("100644", b"ok\n")})
        res = git_safe.commit_verified_tree(self.repo, binding, "only ok")
        tree_files = _raw_git(self.repo, "ls-tree", "-r", "--name-only", res.commit_oid).stdout.decode().splitlines()
        self.assertEqual(sorted(tree_files), ["base.txt", "ok.txt"])

    def test_04_preplanted_corrupt_git_object_is_detected_by_readback(self) -> None:
        data, evil = b"approved\n", b"EVIL\n"
        oid = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
        obj_path = self.repo / ".git" / "objects" / oid[:2] / oid[2:]
        obj_path.parent.mkdir(parents=True, exist_ok=True)
        obj_path.write_bytes(zlib.compress(b"blob %d\0" % len(evil) + evil))
        with self.assertRaises(git_safe.GitStagingMismatch):
            git_safe.stage_approved(self.repo, {"target.txt": ("100644", data)})

    def test_05_binding_single_use_missing_and_tampered_rejected(self) -> None:
        with self.assertRaises(git_safe.GitPolicyError):
            git_safe.commit_verified_tree(self.repo, None, "missing")  # type: ignore[arg-type]

        binding = git_safe.stage_approved(self.repo, {"a.txt": ("100644", b"a\n")})
        tampered = dataclasses.replace(binding, tree_oid="0" * 40)
        with self.assertRaises(git_safe.GitStagingMismatch):
            git_safe.commit_verified_tree(self.repo, tampered, "tampered")

        git_safe.commit_verified_tree(self.repo, binding, "first")
        with self.assertRaises(git_safe.GitStagingMismatch):
            git_safe.commit_verified_tree(self.repo, binding, "second")

    def test_06_head_switch_to_branch_sharing_same_oid_refuses_victim_advance(self) -> None:
        _raw_git(self.repo, "branch", "victim")
        victim_before = _raw_git(self.repo, "rev-parse", "victim").stdout
        binding = git_safe.stage_approved(self.repo, {"a.txt": ("100644", b"a\n")})
        _raw_git(self.repo, "symbolic-ref", "HEAD", "refs/heads/victim")
        with self.assertRaises(git_safe.GitStagingMismatch):
            git_safe.commit_verified_tree(self.repo, binding, "switched")
        self.assertEqual(_raw_git(self.repo, "rev-parse", "victim").stdout, victim_before)

    def test_07_concurrent_ref_update_fails_cas(self) -> None:
        binding = git_safe.stage_approved(self.repo, {"a.txt": ("100644", b"a\n")})
        _raw_git(self.repo, "commit", "--allow-empty", "-q", "-m", "concurrent")
        with self.assertRaises(git_safe.GitStagingMismatch):
            git_safe.commit_verified_tree(self.repo, binding, "stale base")

    def test_08_index_lock_and_permissions_untouched(self) -> None:
        idx = self.repo / ".git" / "index"
        before_mode = idx.stat().st_mode & 0o777
        before_bytes = idx.read_bytes()
        lock = self.repo / ".git" / "index.lock"
        lock.write_bytes(b"held-by-other")
        binding = git_safe.stage_approved(self.repo, {"a.txt": ("100644", b"a\n")})
        git_safe.commit_verified_tree(self.repo, binding, "no shared index")
        self.assertEqual(lock.read_bytes(), b"held-by-other")
        self.assertEqual(idx.read_bytes(), before_bytes)
        self.assertEqual(idx.stat().st_mode & 0o777, before_mode)

    def test_09_empty_proposal_and_empty_commit_prevented(self) -> None:
        with self.assertRaises(git_safe.GitPolicyError):
            git_safe.stage_approved(self.repo, {})
        # Same content as base.txt -> no tree change -> refused
        with self.assertRaises(git_safe.GitStagingMismatch):
            git_safe.stage_approved(self.repo, {"base.txt": ("100644", b"base\n")})

    def test_10_deletion_and_unchanged_entries_verified(self) -> None:
        binding = git_safe.stage_approved(self.repo, {"base.txt": None, "new.txt": ("100644", b"new\n")})
        res = git_safe.commit_verified_tree(self.repo, binding, "replace")
        files = _raw_git(self.repo, "ls-tree", "-r", "--name-only", res.commit_oid).stdout.decode().splitlines()
        self.assertEqual(files, ["new.txt"])

    def test_11_direct_add_commit_and_unverified_push_refused(self) -> None:
        with self.assertRaises(git_safe.GitPolicyError):
            git_safe.run_git(("add", "--", "base.txt"), cwd=self.repo)
        with self.assertRaises(git_safe.GitPolicyError):
            git_safe.run_git(("commit", "-m", "x"), cwd=self.repo)
        with self.assertRaises(git_safe.GitPolicyError):
            git_safe.push_to_github(cwd=self.repo, url="https://github.com/o/r.git", branch="aios/autorepair/b", token="tok")

    def test_12_push_verified_commit_rejects_tampered_result_and_binds_oid(self) -> None:
        _raw_git(self.repo, "checkout", "-q", "-b", "aios/autorepair/fix1")
        binding = git_safe.stage_approved(self.repo, {"a.txt": ("100644", b"a\n")})
        res = git_safe.commit_verified_tree(self.repo, binding, "fix")
        tampered = dataclasses.replace(res, commit_oid="0" * 40)
        with self.assertRaises(git_safe.GitStagingMismatch):
            git_safe.push_verified_commit(cwd=self.repo, url="https://github.com/o/r.git", verified=tampered, token="tok")

    def test_13_timeout_enforced_across_add_commit_push(self) -> None:
        with self.assertRaises(subprocess.TimeoutExpired):
            git_safe.stage_approved(self.repo, {"a.txt": ("100644", b"a\n")}, timeout=1e-9)

    def test_14_info_attributes_toctou_deterministic_and_repeated_20x(self) -> None:
        # Explains intermittent test_f5_toctou_residual_info_attributes: thread scheduling may miss
        # the _snapshot -> verify_unchanged window. Verified deterministically + 20x.
        for _ in range(20):
            vetted = git_safe._vet(self.repo)
            info_attr = self.repo / ".git" / "info" / "attributes"
            info_attr.parent.mkdir(exist_ok=True)
            info_attr.write_text("* filter=evil\n", encoding="utf-8")
            with self.assertRaises(git_safe.GitConfigTampered):
                vetted.verify_unchanged()
            info_attr.unlink()


if __name__ == "__main__":
    unittest.main(verbosity=2)
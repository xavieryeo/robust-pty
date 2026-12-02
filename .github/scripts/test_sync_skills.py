"""Tests for sync_skills.sh. Run: python3 -B -m unittest discover -s .github/scripts -v

Each test builds a throwaway repository plus a bare "origin" and runs the same
--push path the workflow runs. Results are read back with plain git commands,
independently of the code under test. Git is isolated from the user's and the
system's configuration.
"""
from __future__ import annotations

import os
import subprocess
import shlex
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).with_name("sync_skills.sh").resolve()
A, C = ".agents/skills", ".claude/skills"
LEAKY_GIT_VARS = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
                  "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE", "GIT_CEILING_DIRECTORIES")


class SyncTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        config = self.tmp / "empty-gitconfig"
        config.write_text("")
        env = mock.patch.dict(os.environ, {
            "GIT_CONFIG_GLOBAL": str(config), "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.invalid",
            "GIT_TERMINAL_PROMPT": "0"})
        env.start()
        self.addCleanup(env.stop)
        for name in LEAKY_GIT_VARS:
            os.environ.pop(name, None)
        self.origin, self.repo = self.tmp / "origin.git", self.tmp / "work"
        self.git(self.tmp, "init", "-q", "--bare", "-b", "main", str(self.origin))
        self.git(self.tmp, "init", "-q", "-b", "main", str(self.repo))
        self.git(self.repo, "remote", "add", "origin", str(self.origin))

    # helpers -------------------------------------------------------------
    def git(self, cwd, *args, stdin=b"") -> str:
        proc = subprocess.run(["git", "-C", str(cwd), *args], input=stdin,
                              capture_output=True, check=True)
        return proc.stdout.decode().strip()

    def write(self, rel, data=b"x\n"):
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def both(self, rel, data=b"x\n"):
        self.write(f"{A}/{rel}", data)
        self.write(f"{C}/{rel}", data)

    def remove(self, rel):
        (self.repo / rel).unlink()

    def commit(self, message="change", add=True) -> str:
        if add:
            self.git(self.repo, "add", "-A")
        self.git(self.repo, "commit", "-q", "--allow-empty", "-m", message)
        self.git(self.repo, "push", "-q", "origin", "HEAD:refs/heads/main")
        return self.git(self.repo, "rev-parse", "HEAD")

    def start(self, files: dict) -> str:
        """Commit identical trees on both sides (a synced starting point)."""
        for rel, data in files.items():
            self.both(rel, data)
        return self.commit("start")

    def inject(self, mode, oid, path):
        """Stage an entry without a file on disk (symlinks, gitlinks)."""
        self.git(self.repo, "update-index", "--add", "--cacheinfo", f"{mode},{oid},{path}")

    def blob(self, data: bytes) -> str:
        return self.git(self.repo, "hash-object", "-w", "--stdin", stdin=data)

    def remote_tip(self) -> str:
        return self.git(self.origin, "rev-parse", "main")

    def snapshot(self, rev, side) -> dict:
        """{path below side: (mode, content)} read straight from origin."""
        raw = subprocess.run(["git", "-C", str(self.origin), "ls-tree", "-r", "-z", rev,
                              "--", side], capture_output=True, check=True).stdout
        out = {}
        for record in filter(None, raw.split(b"\0")):
            meta, path = record.split(b"\t", 1)
            mode, _kind, oid = meta.decode().split()
            content = subprocess.run(["git", "-C", str(self.origin), "cat-file", "blob", oid],
                                     capture_output=True, check=True).stdout
            out[path.decode("utf-8", "surrogateescape")[len(side) + 1:]] = (mode, content)
        return out

    def assert_synced(self, rev, expected: dict):
        want = {k: v if isinstance(v, tuple) else ("100644", v) for k, v in expected.items()}
        self.assertEqual(self.snapshot(rev, A), want)
        self.assertEqual(self.snapshot(rev, C), want)

    def run_sync(self, *args, repo=None):
        result = subprocess.run(
            ["bash", str(SCRIPT), "--repo", str(repo or self.repo), *args],
            capture_output=True, timeout=20)
        return (result.returncode, result.stdout.decode("utf-8", "surrogateescape"),
                result.stderr.decode("utf-8", "surrogateescape"))

    def push_sync(self):
        return self.run_sync("--push", "main")

    def assert_refused(self, *phrases):
        before = self.remote_tip()
        code, _, err = self.push_sync()
        self.assertEqual(code, 3, err)
        self.assertIn("refused, nothing written", err)
        for phrase in phrases:
            self.assertIn(phrase, err)
        self.assertEqual(self.remote_tip(), before, "nothing may be pushed")

    # Current snapshots are the oracle; history never chooses a winner.
    def test_identical_snapshots_are_a_no_op(self):
        tip = self.start({"a/SKILL.md": b"a\n"})
        code, out, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assertIn("in sync", out)
        self.assertEqual(self.remote_tip(), tip)

    def test_additions_from_both_sides_sync_in_one_commit(self):
        self.start({"shared": b"same\n"})
        self.write(f"{A}/a/new", b"agents\n")
        self.write(f"{C}/c/new", b"claude\n")
        self.write("AGENTS.md", b"rules\n")
        tip = self.commit()
        code, out, err = self.push_sync()
        self.assertEqual(code, 0, err)
        new = self.remote_tip()
        self.assertEqual(self.git(self.origin, "rev-parse", f"{new}^"), tip)
        self.assert_synced(new, {"shared": b"same\n", "a/new": b"agents\n", "c/new": b"claude\n"})
        for side in ("AGENTS.md", "CLAUDE.md"):
            self.assertEqual(self.snapshot(new, side), {"": ("100644", b"rules\n")})
        message = self.git(self.origin, "log", "-1", "--format=%B", new)
        self.assertIn(f"{A}/a/new -> {C}/a/new", message)
        self.assertIn(f"{C}/c/new -> {A}/c/new", out)

    def test_missing_tree_is_created(self):
        self.write(f"{A}/a/SKILL.md", b"a\n")
        self.write(f"{A}/a/references/r.md", b"r\n")
        self.commit()
        code, _, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assert_synced(self.remote_tip(), {"a/SKILL.md": b"a\n", "a/references/r.md": b"r\n"})

    def test_one_sided_edit_refuses_every_copy(self):
        self.start({"existing": b"old\n"})
        self.write(f"{A}/existing", b"new\n")
        self.write(f"{C}/addition", b"not copied\n")
        self.write("AGENTS.md", b"not copied either\n")
        self.commit()
        self.assert_refused("conflict existing", "different content or mode")

    def test_same_path_added_differently_is_refused(self):
        self.write(f"{A}/new", b"agents\n")
        self.write(f"{C}/new", b"claude\n")
        self.commit()
        self.assert_refused("conflict new")

    def test_conflict_is_resolved_by_making_both_copies_identical(self):
        self.start({"existing": b"old\n"})
        self.write(f"{A}/existing", b"new\n")
        self.commit()
        self.assert_refused("conflict existing")
        self.write(f"{C}/existing", b"new\n")
        tip = self.commit()
        code, out, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assertIn("in sync", out)
        self.assertEqual(self.remote_tip(), tip)

    def test_one_sided_deletions_are_restored(self):
        self.write("AGENTS.md", b"rules\n")
        self.write("CLAUDE.md", b"rules\n")
        self.start({"from-agents": b"a\n", "from-claude": b"c\n"})
        self.remove(f"{C}/from-agents")
        self.remove(f"{A}/from-claude")
        self.remove("AGENTS.md")
        self.commit()
        code, _, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assert_synced(self.remote_tip(), {"from-agents": b"a\n", "from-claude": b"c\n"})
        self.assertEqual(self.snapshot(self.remote_tip(), "AGENTS.md"), {"": ("100644", b"rules\n")})

    def test_deleting_both_copies_removes_them(self):
        self.write("AGENTS.md", b"rules\n")
        self.write("CLAUDE.md", b"rules\n")
        self.start({"removed": b"old\n", "kept": b"keep\n"})
        for side in (A, C):
            self.remove(f"{side}/removed")
        self.remove("AGENTS.md")
        self.remove("CLAUDE.md")
        tip = self.commit()
        code, _, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assertEqual(self.remote_tip(), tip)
        self.assert_synced(tip, {"kept": b"keep\n"})
        self.assertEqual(self.snapshot(tip, "AGENTS.md"), {})
        self.assertEqual(self.snapshot(tip, "CLAUDE.md"), {})

    def test_delete_against_edit_copies_the_surviving_file(self):
        self.start({"existing": b"old\n"})
        self.remove(f"{A}/existing")
        self.write(f"{C}/existing", b"new\n")
        self.commit()
        code, _, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assert_synced(self.remote_tip(), {"existing": b"new\n"})

    def test_one_sided_rename_restores_the_old_path(self):
        self.start({"old": b"content\n"})
        os.rename(self.repo / A / "old", self.repo / A / "new")
        self.commit()
        code, _, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assert_synced(self.remote_tip(), {"old": b"content\n", "new": b"content\n"})

    def test_rename_with_old_path_deleted_on_both_sides(self):
        self.start({"old": b"content\n"})
        os.rename(self.repo / A / "old", self.repo / A / "new")
        self.remove(f"{C}/old")
        self.commit()
        code, _, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assert_synced(self.remote_tip(), {"new": b"content\n"})

    def test_mode_difference_is_a_conflict(self):
        self.start({"run": b"same\n"})
        self.git(self.repo, "update-index", "--chmod=+x", f"{A}/run")
        self.commit(add=False)
        self.assert_refused("conflict run")

    def test_instruction_difference_refuses_skill_additions(self):
        self.write("AGENTS.md", b"agents rules\n")
        self.write("CLAUDE.md", b"claude rules\n")
        self.write(f"{A}/new", b"not copied\n")
        self.commit()
        self.assert_refused("conflict AGENTS.md / CLAUDE.md")

    def test_instruction_mode_difference_is_a_conflict(self):
        self.write("AGENTS.md", b"rules\n")
        self.write("CLAUDE.md", b"rules\n")
        self.commit()
        self.git(self.repo, "update-index", "--chmod=+x", "CLAUDE.md")
        self.commit(add=False)
        self.assert_refused("conflict AGENTS.md / CLAUDE.md")

    def test_unusual_filenames_are_copied_exactly(self):
        self.start({})
        names = ("space ü.md", "tab\tand\nnewline.md", "raw-\udcff.md", "$(touch PWNED)", "quote'[]*")
        for name in names:
            self.write(f"{A}/{name}", b"data\n")
        self.commit()
        code, _, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assert_synced(self.remote_tip(), dict.fromkeys(names, b"data\n"))
        self.assertFalse((self.repo / "PWNED").exists())

    def test_git_blobs_ignore_worktree_conversion_settings(self):
        self.start({})
        self.git(self.repo, "config", "core.autocrlf", "true")
        self.git(self.repo, "config", "core.fileMode", "false")
        self.git(self.repo, "config", "core.ignoreCase", "true")
        contents = {"Case": ("100755", b"line\r\n"), "case": ("100644", b"\x00\xff\n")}
        for name, (mode, data) in contents.items():
            self.inject(mode, self.blob(data), f"{A}/{name}")
        self.commit(add=False)
        code, _, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assert_synced(self.remote_tip(), contents)

    def test_worktree_index_and_other_files_are_untouched(self):
        self.start({})
        self.write("README.md", b"readme\n")
        self.write(".claude/settings.json", b"{}\n")
        self.write(f"{A}/new", b"committed\n")
        tip = self.commit()
        self.write("README.md", b"staged readme\n")
        self.git(self.repo, "add", "README.md")
        self.write(f"{A}/new", b"uncommitted local edit\n")
        status = self.git(self.repo, "status", "--porcelain")
        index = (self.repo / ".git/index").read_bytes()
        code, _, err = self.push_sync()
        self.assertEqual(code, 0, err)
        new = self.remote_tip()
        for other in ("README.md", ".claude/settings.json"):
            self.assertEqual(self.git(self.origin, "rev-parse", f"{new}:{other}"),
                             self.git(self.origin, "rev-parse", f"{tip}:{other}"))
        self.assertEqual(self.git(self.repo, "rev-parse", "HEAD"), tip)
        self.assertEqual((self.repo / ".git/index").read_bytes(), index)
        self.assertEqual(self.git(self.repo, "status", "--porcelain"), status)
        self.assertEqual((self.repo / A / "new").read_bytes(), b"uncommitted local edit\n")
        self.assert_synced(new, {"new": b"committed\n"})

    # Unsupported Git objects are refused even if the mirrors already match.
    def test_identical_symlinks_are_refused(self):
        self.start({})
        oid = self.blob(b"target")
        for side in (A, C):
            self.inject("120000", oid, f"{side}/link")
        self.commit(add=False)
        self.assert_refused("only regular files", "git mode 120000")

    def test_submodule_is_refused(self):
        tip = self.start({})
        self.inject("160000", tip, f"{A}/vendored")
        self.commit(add=False)
        self.assert_refused(f"{A}/vendored (git mode 160000)")

    def test_skill_root_must_be_a_directory(self):
        self.start({})
        self.inject("120000", self.blob(b"elsewhere"), A)
        self.commit(add=False)
        self.assert_refused(f"{A} must be a directory", "git mode 120000")

    def test_parent_file_cannot_be_replaced_by_a_directory(self):
        self.write(".claude", b"unrelated\n")
        self.write(f"{A}/new", b"new\n")
        self.commit()
        self.assert_refused(".claude must be a directory")

    def test_instruction_symlink_is_refused(self):
        self.write("AGENTS.md", b"rules\n")
        self.commit()
        self.inject("120000", self.blob(b"AGENTS.md"), "CLAUDE.md")
        self.commit(add=False)
        self.assert_refused("CLAUDE.md (git mode 120000)")

    def test_instruction_directory_is_refused(self):
        self.write("AGENTS.md/rules", b"rules\n")
        self.commit()
        self.assert_refused("AGENTS.md must be a file, not a directory")

    def test_file_and_directory_additions_conflict(self):
        self.write(f"{A}/x", b"file\n")
        self.write(f"{C}/x/y", b"nested file\n")
        self.commit()
        self.assert_refused("file/directory conflict")

    def test_reversed_file_and_directory_additions_conflict(self):
        self.write(f"{C}/x", b"file\n")
        self.write(f"{A}/x/y", b"nested file\n")
        self.commit()
        self.assert_refused("file/directory conflict")

    def test_check_mode_reports_without_writing(self):
        self.write(f"{C}/new", b"new\n")
        tip = self.commit()
        index = (self.repo / ".git/index").read_bytes()
        objects = self.git(self.repo, "count-objects", "-v")
        code, out, err = self.run_sync("--rev", "HEAD")
        self.assertEqual(code, 1, err)
        self.assertIn(f"{C}/new -> {A}/new", out)
        self.assertEqual(self.remote_tip(), tip)
        self.assertEqual((self.repo / ".git/index").read_bytes(), index)
        self.assertEqual(self.git(self.repo, "count-objects", "-v"), objects)

    def test_shallow_clone_can_sync_without_history(self):
        self.start({"shared": b"same\n"})
        self.write(f"{A}/new", b"new\n")
        self.commit()
        shallow = self.tmp / "shallow"
        self.git(self.tmp, "clone", "-q", "--depth", "1", f"file://{self.origin}", str(shallow))
        code, _, err = self.run_sync("--push", "main", repo=shallow)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.git(shallow, "rev-parse", "--is-shallow-repository"), "true")
        self.assert_synced(self.remote_tip(), {"shared": b"same\n", "new": b"new\n"})

    def test_usage_errors(self):
        for args in (("--rev", "HEAD", "--push", "main"), ("--rev",), ("--unknown",)):
            with self.subTest(args=args):
                self.assertEqual(self.run_sync(*args)[0], 2)

    # Real hooks exercise rejected pushes through the Bash CLI.
    def hook(self, repo, name, body):
        path = repo / "hooks" / name
        path.write_text("#!/bin/sh\nset -eu\nunset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE\n" + body)
        path.chmod(0o755)

    def test_retries_when_branch_moves_during_sync(self):
        self.write(f"{A}/new", b"new\n")
        self.commit()
        other = self.tmp / "other-clone"
        self.git(self.tmp, "clone", "-q", str(self.origin), str(other))
        (other / "README.md").write_bytes(b"concurrent\n")
        self.git(other, "add", "README.md")
        self.git(other, "commit", "-q", "-m", "concurrent push")
        raced = self.git(other, "rev-parse", "HEAD")
        self.hook(self.repo / ".git", "pre-push",
                  'rm -- "$0"\n' + f"git -C {shlex.quote(str(other))} push -q origin HEAD:refs/heads/main\n")
        code, _, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assertIn("push attempt 1 rejected", err)
        new = self.remote_tip()
        self.assertEqual(self.git(self.origin, "rev-parse", f"{new}^"), raced)
        self.assertEqual(self.git(self.origin, "show", f"{new}:README.md"), "concurrent")
        self.assert_synced(new, {"new": b"new\n"})

    def test_gives_up_when_push_keeps_failing(self):
        self.write(f"{A}/new", b"new\n")
        tip = self.commit()
        self.hook(self.origin, "pre-receive", "exit 1\n")
        code, _, err = self.push_sync()
        self.assertEqual(code, 4)
        self.assertIn("gave up after 3 attempts", err)
        self.assertEqual(self.remote_tip(), tip)

    def test_unknown_branch_is_a_git_error(self):
        self.start({})
        code, _, err = self.run_sync("--push", "no-such-branch")
        self.assertEqual(code, 4, err)
        self.assertIn("no-such-branch", err)


if __name__ == "__main__":
    unittest.main()

"""Tests for sync_skills.py. Run: python3 -B -m unittest discover -s .github/scripts -v

Each test builds a throwaway repository plus a bare "origin" and runs the same
--push path the workflow runs. Results are read back with plain git commands,
independently of the code under test. Git is isolated from the user's and the
system's configuration.
"""
from __future__ import annotations

import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_skills as s  # noqa: E402

A, C = s.AGENTS, s.CLAUDE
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
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = s.main(["--repo", str(repo or self.repo), *args])
        return code, out.getvalue(), err.getvalue()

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

    # propagation -----------------------------------------------------------
    def test_in_sync_is_a_no_op(self):
        tip = self.start({"a/SKILL.md": b"a\n"})
        code, out, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assertIn("in sync", out)
        self.assertEqual(self.remote_tip(), tip)

    def test_agents_change_is_copied_to_claude(self):
        self.start({"a/SKILL.md": b"old\n", "b/SKILL.md": b"b\n"})
        self.write(f"{A}/a/SKILL.md", b"new\n")
        tip = self.commit()
        code, out, err = self.push_sync()
        self.assertEqual(code, 0, err)
        new = self.remote_tip()
        self.assertEqual(self.git(self.origin, "rev-parse", f"{new}^"), tip, "fast-forward")
        self.assert_synced(new, {"a/SKILL.md": b"new\n", "b/SKILL.md": b"b\n"})
        message = self.git(self.origin, "log", "-1", "--format=%B", new)
        self.assertIn(f"{A} -> {C}: update a/SKILL.md", message)
        self.assertIn("Base: ", message)

    def test_claude_create_and_delete_are_copied_to_agents(self):
        self.start({"a/SKILL.md": b"a\n", "b/SKILL.md": b"b\n"})
        self.write(f"{C}/c/SKILL.md", b"c\n")
        self.remove(f"{C}/b/SKILL.md")
        self.commit()
        code, out, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assertIn(f"{C} -> {A}: create c/SKILL.md", out)
        self.assertIn(f"{C} -> {A}: delete b/SKILL.md", out)
        self.assert_synced(self.remote_tip(), {"a/SKILL.md": b"a\n", "c/SKILL.md": b"c\n"})

    def test_independent_changes_on_both_sides_are_combined(self):
        self.start({"a/SKILL.md": b"a\n", "b/SKILL.md": b"b\n"})
        self.write(f"{A}/a/SKILL.md", b"a2\n")
        self.remove(f"{C}/b/SKILL.md")
        self.write(f"{C}/c/SKILL.md", b"c\n")
        self.commit()
        self.assertEqual(self.push_sync()[0], 0)
        self.assert_synced(self.remote_tip(), {"a/SKILL.md": b"a2\n", "c/SKILL.md": b"c\n"})

    def test_changes_from_several_unsynced_commits(self):
        # The base is the last commit where the trees matched, not the parent:
        # a skipped or failed run is caught up by the next one.
        self.start({"a/SKILL.md": b"a\n", "b/SKILL.md": b"b\n"})
        self.write(f"{A}/a/SKILL.md", b"a2\n")
        self.commit("agents edit")
        self.write(f"{C}/b/SKILL.md", b"b2\n")
        self.commit("claude edit")
        code, _, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assert_synced(self.remote_tip(), {"a/SKILL.md": b"a2\n", "b/SKILL.md": b"b2\n"})

    def test_rename_and_file_replaced_by_directory(self):
        self.start({"a/x": b"file\n", "a/old.md": b"o\n"})
        self.remove(f"{A}/a/x")
        self.write(f"{A}/a/x/y.md", b"y\n")
        os.rename(self.repo / A / "a" / "old.md", self.repo / A / "a" / "new.md")
        self.commit()
        code, _, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assert_synced(self.remote_tip(), {"a/x/y.md": b"y\n", "a/new.md": b"o\n"})

    def test_executable_mode_is_copied(self):
        self.start({"a/run.py": b"#!/usr/bin/env python3\n"})
        path = self.repo / A / "a" / "run.py"
        path.chmod(0o755)  # on disk too, so `git add -A` keeps the mode on POSIX
        self.git(self.repo, "update-index", "--chmod=+x", f"{A}/a/run.py")
        self.commit()
        self.assertEqual(self.push_sync()[0], 0)
        self.assert_synced(self.remote_tip(),
                           {"a/run.py": ("100755", b"#!/usr/bin/env python3\n")})

    def test_unusual_file_names_are_copied_exactly(self):
        self.start({"a/SKILL.md": b"a\n"})
        names = ("a/my file ünïcode.md", "a/tab\tand\nnewline.md", "a/raw-\udcff.md")
        for name in names:
            self.write(f"{A}/{name}", b"u\n")
        self.commit()
        code, _, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assert_synced(self.remote_tip(),
                           {"a/SKILL.md": b"a\n", **dict.fromkeys(names, b"u\n")})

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

    def test_missing_claude_tree_is_created_from_agents(self):
        self.write(f"{A}/a/SKILL.md", b"a\n")
        self.write(f"{A}/a/references/r.md", b"r\n")
        self.commit("agents only")
        code, _, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assert_synced(self.remote_tip(), {"a/SKILL.md": b"a\n", "a/references/r.md": b"r\n"})

    def test_worktree_index_and_other_files_are_untouched(self):
        self.start({"a/SKILL.md": b"a\n"})
        self.write("README.md", b"readme\n")
        self.write(".claude/settings.json", b"{}\n")
        self.write(f"{A}/a/SKILL.md", b"a2\n")
        tip = self.commit()
        self.write("README.md", b"staged readme\n")
        self.git(self.repo, "add", "README.md")
        self.write(f"{C}/a/SKILL.md", b"uncommitted local edit\n")
        index = (self.repo / ".git/index").read_bytes()
        status = self.git(self.repo, "status", "--porcelain")
        code, _, err = self.push_sync()
        self.assertEqual(code, 0, err)
        new = self.remote_tip()
        for other in ("README.md", ".claude/settings.json"):
            self.assertEqual(self.git(self.origin, "rev-parse", f"{new}:{other}"),
                             self.git(self.origin, "rev-parse", f"{tip}:{other}"))
        self.assertEqual(self.git(self.repo, "rev-parse", "HEAD"), tip, "local HEAD unchanged")
        self.assertEqual((self.repo / ".git/index").read_bytes(), index, "index unchanged")
        self.assertEqual(self.git(self.repo, "status", "--porcelain"), status)
        self.assertEqual((self.repo / C / "a/SKILL.md").read_bytes(), b"uncommitted local edit\n")
        self.assert_synced(new, {"a/SKILL.md": b"a2\n"})

    # refusals ------------------------------------------------------------
    def test_same_path_changed_differently_is_a_conflict(self):
        self.start({"a/SKILL.md": b"a\n", "b/SKILL.md": b"b\n"})
        self.write(f"{A}/a/SKILL.md", b"from agents\n")
        self.write(f"{C}/a/SKILL.md", b"from claude\n")
        self.write(f"{A}/b/SKILL.md", b"unrelated\n")
        self.commit()
        self.assert_refused("conflict a/SKILL.md", "1 conflict(s)")

    def test_conflict_is_resolved_by_making_copies_identical(self):
        self.start({"a/SKILL.md": b"a\n", "b/SKILL.md": b"b\n"})
        self.write(f"{A}/a/SKILL.md", b"from agents\n")
        self.write(f"{C}/a/SKILL.md", b"from claude\n")
        self.write(f"{A}/b/SKILL.md", b"b2\n")
        self.commit()
        self.write(f"{C}/a/SKILL.md", b"from agents\n")  # the user picks one
        self.commit("resolve")
        code, _, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assert_synced(self.remote_tip(), {"a/SKILL.md": b"from agents\n", "b/SKILL.md": b"b2\n"})

    def test_same_change_on_both_sides_needs_nothing(self):
        self.start({"a/SKILL.md": b"a\n"})
        self.both("a/SKILL.md", b"same\n")
        tip = self.commit()
        self.assertEqual(self.push_sync()[0], 0)
        self.assertEqual(self.remote_tip(), tip)

    def test_differing_trees_without_any_matching_commit_conflict(self):
        self.write(f"{A}/a/SKILL.md", b"agents\n")
        self.write(f"{C}/a/SKILL.md", b"claude\n")
        self.commit("root with differing trees")
        self.assert_refused("conflict a/SKILL.md", "start of history")

    def test_symlink_is_refused(self):
        self.start({"a/SKILL.md": b"a\n"})
        self.inject("120000", self.blob(b"SKILL.md"), f"{C}/a/link.md")
        self.commit(add=False)
        self.assert_refused("only regular files", f"{C}/a/link.md (git mode 120000)")

    def test_submodule_is_refused(self):
        tip = self.start({"a/SKILL.md": b"a\n"})
        self.inject("160000", tip, f"{A}/a/vendored")
        self.commit(add=False)
        self.assert_refused(f"{A}/a/vendored (git mode 160000)")

    def assert_invalid_skill_root(self, mode):
        tip = self.start({})
        self.write("AGENTS.md", b"rules\n")  # this pair must not be synced either
        self.git(self.repo, "add", "AGENTS.md")
        oid = tip if mode == "160000" else self.blob(b"target")
        self.inject(mode, oid, A)
        self.commit(add=False)
        self.assert_refused(f"{A} must be a directory", f"git mode {mode}")

    def test_skill_root_file_is_refused(self):
        self.assert_invalid_skill_root("100644")

    def test_skill_root_symlink_is_refused(self):
        self.assert_invalid_skill_root("120000")

    def test_skill_root_submodule_is_refused(self):
        self.assert_invalid_skill_root("160000")

    def test_independent_file_and_directory_additions_conflict(self):
        self.start({})
        self.write(f"{A}/x", b"file\n")
        self.write(f"{C}/x/y", b"nested file\n")
        self.write("AGENTS.md", b"rules\n")
        self.commit()
        self.assert_refused("file/directory conflict", "x")

    def test_delete_against_edit_conflicts(self):
        self.start({"a/SKILL.md": b"a\n"})
        self.remove(f"{A}/a/SKILL.md")
        self.write(f"{C}/a/SKILL.md", b"edit\n")
        self.commit()
        self.assert_refused("conflict a/SKILL.md")

    # instruction files (AGENTS.md <-> CLAUDE.md) --------------------------
    def instructions(self, data):
        self.write("AGENTS.md", data)
        self.write("CLAUDE.md", data)

    def assert_instructions(self, rev, data, mode="100644"):
        for side in ("AGENTS.md", "CLAUDE.md"):
            self.assertEqual(self.snapshot(rev, side), {"": (mode, data)}, side)

    def test_agents_md_change_is_copied_to_claude_md(self):
        self.instructions(b"rules\n")
        self.start({"a/SKILL.md": b"a\n"})
        self.write("AGENTS.md", b"new rules\n")
        tip = self.commit()
        code, out, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assertIn("AGENTS.md -> CLAUDE.md: update\n", out)
        new = self.remote_tip()
        self.assertEqual(self.git(self.origin, "rev-parse", f"{new}^"), tip, "fast-forward")
        self.assert_instructions(new, b"new rules\n")
        self.assert_synced(new, {"a/SKILL.md": b"a\n"})
        message = self.git(self.origin, "log", "-1", "--format=%B", new)
        self.assertIn("Base: ", message)
        self.assertIn("(AGENTS.md <-> CLAUDE.md)", message)

    def test_missing_claude_md_is_created_from_agents_md(self):
        self.write("AGENTS.md", b"rules\n")
        self.commit("agents only")
        code, out, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assertIn("AGENTS.md -> CLAUDE.md: create", out)
        self.assert_instructions(self.remote_tip(), b"rules\n")

    def test_skill_and_instruction_changes_sync_in_one_commit(self):
        self.instructions(b"rules\n")
        self.start({"a/SKILL.md": b"a\n"})
        self.write("CLAUDE.md", b"claude rules\n")
        self.write(f"{A}/a/SKILL.md", b"a2\n")
        tip = self.commit()
        code, out, err = self.push_sync()
        self.assertEqual(code, 0, err)
        new = self.remote_tip()
        self.assertEqual(self.git(self.origin, "rev-parse", f"{new}^"), tip, "one sync commit")
        self.assert_instructions(new, b"claude rules\n")
        self.assert_synced(new, {"a/SKILL.md": b"a2\n"})

    def test_each_pair_has_its_own_base(self):
        # The skill trees stop matching in the second commit while the two
        # instruction files still match there. A base shared by both pairs
        # (the first commit) would see both instruction files changed and
        # report a false conflict.
        self.instructions(b"v1\n")
        self.start({"a/SKILL.md": b"a\n"})
        self.write(f"{A}/a/SKILL.md", b"a2\n")
        self.instructions(b"v2\n")
        self.commit("unsynced skill edit; instructions edited alike")
        self.write("CLAUDE.md", b"v3\n")
        self.commit("claude edit")
        code, _, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assert_instructions(self.remote_tip(), b"v3\n")
        self.assert_synced(self.remote_tip(), {"a/SKILL.md": b"a2\n"})

    def test_instruction_conflict_refuses_the_whole_run(self):
        self.instructions(b"rules\n")
        self.start({"a/SKILL.md": b"a\n"})
        self.write("AGENTS.md", b"from agents\n")
        self.write("CLAUDE.md", b"from claude\n")
        self.write(f"{A}/a/SKILL.md", b"unrelated\n")  # not synced either
        self.commit()
        self.assert_refused("conflict AGENTS.md: changed differently in AGENTS.md and CLAUDE.md")

    def test_mode_difference_is_not_a_base(self):
        # The second commit has equal blobs but different modes. Taking it as
        # the base would make CLAUDE.md the only side that changed and drop
        # AGENTS.md's mode change silently; both sides changed since the start.
        self.instructions(b"rules\n")
        self.start({"a/SKILL.md": b"a\n"})
        (self.repo / "AGENTS.md").chmod(0o755)
        self.git(self.repo, "update-index", "--chmod=+x", "AGENTS.md")
        self.commit("agents chmod")
        self.write("CLAUDE.md", b"claude rules\n")
        self.commit("claude edit")
        self.assert_refused("conflict AGENTS.md")

    def test_deleting_one_instruction_file_is_refused(self):
        self.instructions(b"rules\n")
        self.start({"a/SKILL.md": b"a\n"})
        self.remove("CLAUDE.md")
        self.commit()
        self.assert_refused("CLAUDE.md was deleted but AGENTS.md was not")
        self.remove("AGENTS.md")  # deleting both stops syncing them
        tip = self.commit("delete both")
        code, out, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assertIn("in sync", out)
        self.assertEqual(self.remote_tip(), tip)

    def test_claude_md_symlink_is_refused(self):
        self.write("AGENTS.md", b"rules\n")
        self.start({"a/SKILL.md": b"a\n"})
        self.inject("120000", self.blob(b"AGENTS.md"), "CLAUDE.md")
        self.commit(add=False)
        self.assert_refused("only regular files", "CLAUDE.md (git mode 120000)")

    def test_agents_md_directory_is_refused(self):
        self.write("AGENTS.md/rules.md", b"rules\n")
        self.write("CLAUDE.md", b"rules\n")
        self.start({"a/SKILL.md": b"a\n"})
        self.assert_refused("AGENTS.md must be a file, not a directory")

    # check mode ----------------------------------------------------------
    def test_check_mode_reports_without_writing(self):
        self.start({"a/SKILL.md": b"a\n"})
        self.write(f"{C}/a/SKILL.md", b"a2\n")
        tip = self.commit()
        code, out, _ = self.run_sync("--rev", "HEAD")
        self.assertEqual(code, 1)
        self.assertIn(f"{C} -> {A}: update a/SKILL.md", out)
        self.assertEqual(self.remote_tip(), tip)
        self.assertEqual(self.push_sync()[0], 0)
        self.git(self.repo, "fetch", "-q", "origin", "main")
        self.assertEqual(self.run_sync("--rev", "FETCH_HEAD")[0], 0)

    def test_shallow_clone_without_base_is_an_error(self):
        self.start({"a/SKILL.md": b"a\n"})
        self.write(f"{A}/a/SKILL.md", b"a2\n")
        self.commit()
        shallow = self.tmp / "shallow"
        self.git(self.tmp, "clone", "-q", "--depth", "1", f"file://{self.origin}", str(shallow))
        code, _, err = self.run_sync("--rev", "HEAD", repo=shallow)
        self.assertEqual(code, 4, err)
        self.assertIn("fetch-depth: 0", err)

    def test_usage_errors(self):
        with self.assertRaises(SystemExit) as ctx, redirect_stderr(io.StringIO()):
            s.main(["--repo", str(self.repo), "--rev", "HEAD", "--push", "main"])
        self.assertEqual(ctx.exception.code, 2)

    # pushing -------------------------------------------------------------
    def test_retries_when_branch_moves_during_sync(self):
        self.start({"a/SKILL.md": b"a\n"})
        self.write(f"{A}/a/SKILL.md", b"a2\n")
        self.commit()
        real_git, raced = s.git, []
        other = self.tmp / "other-clone"  # so the local HEAD does not move

        def racing_git(repo, *args, **kwargs):
            if args[0] == "push" and not raced:  # someone else pushes first
                self.git(self.tmp, "clone", "-q", str(self.origin), str(other))
                (other / "README.md").write_bytes(b"concurrent\n")
                self.git(other, "add", "README.md")
                self.git(other, "commit", "-q", "-m", "concurrent push")
                self.git(other, "push", "-q", "origin", "HEAD:refs/heads/main")
                raced.append(self.git(other, "rev-parse", "HEAD"))
            return real_git(repo, *args, **kwargs)

        with mock.patch.object(s, "git", racing_git):
            code, out, err = self.push_sync()
        self.assertEqual(code, 0, err)
        self.assertIn("push attempt 1 rejected", err)
        new = self.remote_tip()
        self.assertEqual(self.git(self.origin, "rev-parse", f"{new}^"), raced[0],
                         "sync commit rebuilt on top of the concurrent push")
        self.assertEqual(self.git(self.origin, "show", f"{new}:README.md"), "concurrent")
        self.assert_synced(new, {"a/SKILL.md": b"a2\n"})

    def test_gives_up_when_push_keeps_failing(self):
        self.start({"a/SKILL.md": b"a\n"})
        self.write(f"{A}/a/SKILL.md", b"a2\n")
        tip = self.commit()
        real_git = s.git

        def rejecting_git(repo, *args, **kwargs):
            if args[0] == "push":
                raise s.GitError("git push failed: rejected (simulated)")
            return real_git(repo, *args, **kwargs)

        with mock.patch.object(s, "git", rejecting_git):
            code, _, err = self.push_sync()
        self.assertEqual(code, 4)
        self.assertIn(f"gave up after {s.PUSH_ATTEMPTS} attempts", err)
        self.assertEqual(self.remote_tip(), tip)

    def test_unknown_branch_is_an_error(self):
        self.start({"a/SKILL.md": b"a\n"})
        code, _, err = self.run_sync("--push", "no-such-branch")
        self.assertEqual(code, 4)
        self.assertIn("git fetch", err)


if __name__ == "__main__":
    unittest.main()

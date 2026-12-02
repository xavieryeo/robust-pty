#!/usr/bin/env python3
"""Keep .agents/skills (Codex) and .claude/skills (Claude Code) identical.

Run by .github/workflows/sync-skills.yml after every push that touches either
tree. It works on git objects only, never the working tree or the real index,
so filesystem case rules, line-ending conversion and file permissions on the
machine running it cannot affect the result: contents and modes are copied as
the exact git blobs.

Which side changed is decided against the base: the most recent commit in the
first-parent history of the checked commit where both trees were identical
(both absent also counts). For each path that differs between the two trees:

  * changed only under .agents/skills since the base -> copied to .claude/skills
  * changed only under .claude/skills since the base -> copied to .agents/skills
  * changed differently on both sides                -> conflict; nothing written

Deletions and renames propagate the same way. Only regular files (git modes
100644 and 100755) are supported; symlinks and submodules are refused.

Exit codes: 0 in sync, or sync commit pushed; 1 sync needed (check mode);
2 usage error; 3 refused (conflict or unsupported entry); 4 git error.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile

AGENTS = ".agents/skills"
CLAUDE = ".claude/skills"
OTHER = {AGENTS: CLAUDE, CLAUDE: AGENTS}
REGULAR_MODES = frozenset({"100644", "100755"})
PUSH_ATTEMPTS = 3


class Refused(Exception):
    """The trees cannot be synced automatically; nothing was written."""


class GitError(Exception):
    pass


def decode(raw: bytes) -> str:
    # Git paths are bytes; surrogateescape round-trips any of them exactly.
    return raw.decode("utf-8", "surrogateescape")


def encode(text: str) -> bytes:
    return text.encode("utf-8", "surrogateescape")


def git(repo: str, *args: str, stdin: bytes = b"", env=None) -> bytes:
    proc = subprocess.run(["git", "-C", repo, *args], input=stdin,
                          capture_output=True, env=env)
    if proc.returncode != 0:
        detail = decode(proc.stderr).strip() or f"exit status {proc.returncode}"
        raise GitError(f"git {' '.join(args[:2])} failed: {detail}")
    return proc.stdout


def resolve(repo: str, rev: str) -> str:
    return decode(git(repo, "rev-parse", "--verify", "--end-of-options",
                      f"{rev}^{{commit}}")).strip()


def tree_files(repo: str, commit: str, prefix: str) -> dict:
    """{path below prefix: (mode, object id)} for every entry under prefix."""
    out = git(repo, "ls-tree", "-r", "-z", "--full-tree", commit, "--", prefix)
    files = {}
    for record in out.split(b"\0"):
        if not record:
            continue
        meta, raw_path = record.split(b"\t", 1)
        mode, _kind, oid = decode(meta).split(" ")
        path = decode(raw_path)
        if path.startswith(prefix + "/"):
            files[path[len(prefix) + 1:]] = (mode, oid)
    return files


def find_base(repo: str, commit: str):
    """Most recent first-parent ancestor (or commit itself) where the trees match."""
    commits = decode(git(repo, "rev-list", "--first-parent", commit)).split()
    query = "".join(f"{c}:{AGENTS}\n{c}:{CLAUDE}\n" for c in commits)
    answers = decode(git(repo, "cat-file", "--batch-check=%(objectname)",
                         stdin=encode(query))).splitlines()
    for i, candidate in enumerate(commits):
        agents, claude = (None if line.endswith(" missing") else line
                          for line in answers[2 * i:2 * i + 2])
        if agents == claude:
            return candidate
    if git(repo, "rev-parse", "--is-shallow-repository").strip() == b"true":
        raise GitError("no commit where both skill trees match is in the fetched "
                       "history; fetch full history (actions/checkout fetch-depth: 0)")
    # Never matched: compare against empty trees. A path on one side only is
    # copied; a path present on both sides with different content conflicts.
    return None


def plan(repo: str, commit: str):
    """Return (base, head trees, changes, conflicts) for making the trees equal.

    A change is (source side, path, entry); entry None means delete.
    """
    head = {side: tree_files(repo, commit, side) for side in OTHER}
    unsupported = sorted(f"{side}/{path} (git mode {mode})"
                         for side, files in head.items()
                         for path, (mode, _oid) in files.items()
                         if mode not in REGULAR_MODES)
    if unsupported:
        raise Refused("only regular files can be synced; found:\n  "
                      + "\n  ".join(unsupported))
    base = find_base(repo, commit)
    old = tree_files(repo, base, AGENTS) if base else {}  # same for both sides
    changes, conflicts = [], []
    for path in sorted(set(head[AGENTS]) | set(head[CLAUDE]) | set(old)):
        agents, claude = head[AGENTS].get(path), head[CLAUDE].get(path)
        if agents == claude:
            continue
        agents_changed, claude_changed = agents != old.get(path), claude != old.get(path)
        if agents_changed and not claude_changed:
            changes.append((AGENTS, path, agents))
        elif claude_changed and not agents_changed:
            changes.append((CLAUDE, path, claude))
        else:
            conflicts.append(path)
    return base, head, changes, conflicts


def describe(head: dict, changes) -> list:
    lines = []
    for source, path, entry in changes:
        target = OTHER[source]
        action = "delete" if entry is None else ("update" if path in head[target] else "create")
        lines.append(f"{source} -> {target}: {action} {path}")
    return lines


def report(base, head, changes, conflicts) -> None:
    for line in describe(head, changes):
        print(line)
    if conflicts:
        since = base[:12] if base else "the start of history"
        for path in conflicts:
            print(f"conflict {path}: changed differently in {AGENTS} and {CLAUDE} "
                  f"since {since}", file=sys.stderr)
        raise Refused(f"{len(conflicts)} conflict(s). Make both copies of each file "
                      "identical (or revert one side) and push again.")


def make_commit(repo: str, parent: str, base, head: dict, changes) -> str:
    """Create the sync commit on top of parent without touching index or worktree."""
    zero = "0" * len(parent)  # works for SHA-1 and SHA-256 repositories
    # --index-info itself drops entries that clash with a new file or directory
    # of the same name; listing removals first keeps the input unambiguous anyway.
    ordered = sorted(changes, key=lambda change: change[2] is not None)
    records = b"".join(
        encode(f"{entry[0] if entry else '0'} {entry[1] if entry else zero}"
               f"\t{OTHER[source]}/{path}") + b"\0"
        for source, path, entry in ordered)
    message = "\n".join(
        ["Sync skills between .agents/skills and .claude/skills", ""]
        + describe(head, changes)
        + ["", f"Base: {base or 'none (the trees never matched before)'}", ""])
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "GIT_INDEX_FILE": os.path.join(tmp, "index")}
        git(repo, "read-tree", parent, env=env)
        git(repo, "update-index", "-z", "--index-info", stdin=records, env=env)
        tree = decode(git(repo, "write-tree", env=env)).strip()
    return decode(git(repo, "commit-tree", tree, "-p", parent,
                      stdin=encode(message))).strip()


def check(repo: str, rev: str) -> int:
    base, head, changes, conflicts = plan(repo, resolve(repo, rev))
    report(base, head, changes, conflicts)
    if not changes:
        print("sync-skills: in sync")
        return 0
    print(f"sync-skills: {len(changes)} change(s) needed")
    return 1


def push(repo: str, remote: str, branch: str) -> int:
    ref = f"refs/heads/{branch}"
    for attempt in range(1, PUSH_ATTEMPTS + 1):
        git(repo, "fetch", "--quiet", "--no-tags", remote, ref)
        tip = resolve(repo, "FETCH_HEAD")
        base, head, changes, conflicts = plan(repo, tip)
        report(base, head, changes, conflicts)
        if not changes:
            print("sync-skills: in sync")
            return 0
        commit = make_commit(repo, tip, base, head, changes)
        try:
            # A plain push is a compare-and-swap: it is rejected unless the
            # remote branch still points at tip, so nothing is overwritten.
            git(repo, "push", "--quiet", remote, f"{commit}:{ref}")
        except GitError as exc:
            print(f"sync-skills: push attempt {attempt} rejected: {exc}", file=sys.stderr)
            continue
        print(f"sync-skills: pushed {commit} to {branch}")
        return 0
    raise GitError(f"{branch} kept moving; gave up after {PUSH_ATTEMPTS} attempts")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Keep .agents/skills and .claude/skills identical (both directions).")
    parser.add_argument("--repo", default=".", help="path inside the repository")
    mode = parser.add_mutually_exclusive_group()
    # No default: argparse skips its mutual-exclusion check for a value equal
    # to the default, which would let `--rev HEAD --push X` through silently.
    mode.add_argument("--rev",
                      help="report what syncing this commit needs (default: HEAD)")
    mode.add_argument("--push", metavar="BRANCH",
                      help="fetch BRANCH, commit the sync on top of it and push it back")
    parser.add_argument("--remote", default="origin", help="remote for --push")
    args = parser.parse_args(argv)
    try:
        repo = decode(git(args.repo, "rev-parse", "--show-toplevel")).strip()
        if args.push:
            return push(repo, args.remote, args.push)
        return check(repo, args.rev or "HEAD")
    except Refused as exc:
        print(f"sync-skills: refused, nothing written: {exc}", file=sys.stderr)
        return 3
    except GitError as exc:
        print(f"sync-skills: {exc}", file=sys.stderr)
        return 4


if __name__ == "__main__":
    sys.exit(main())

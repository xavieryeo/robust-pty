#!/usr/bin/env python3
"""Keep mirrored agent files identical, in both directions:

  * .agents/skills (Codex) and .claude/skills (Claude Code), whole trees
  * AGENTS.md and CLAUDE.md, single files

Run by .github/workflows/sync-skills.yml after every push that touches any of
them. It works on git objects only, never the working tree or the real index,
so filesystem case rules, line-ending conversion and file permissions on the
machine running it cannot affect the result: contents and modes are copied as
the exact git blobs.

Each pair is synced on its own. Which side changed is decided against the
pair's base: the most recent commit in the first-parent history of the checked
commit where both sides were identical (both absent also counts). For each
path that differs between the two sides:

  * changed only on one side since the base -> copied to the other side
  * changed differently on both sides         -> conflict; nothing written

Deletions and renames inside the skill trees propagate the same way. Deleting
only one of AGENTS.md and CLAUDE.md is refused instead, so removing what looks
like a duplicate cannot delete the project instructions with it; delete both
to stop syncing them. Only regular files (git modes 100644 and 100755) are
supported; symlinks and submodules are refused, and AGENTS.md and CLAUDE.md
must each be a file, not a directory. A conflict or refusal in any pair stops
the whole run: nothing is written for any pair.

Exit codes: 0 in sync, or sync commit pushed; 1 sync needed (check mode);
2 usage error; 3 refused (conflict or unsupported entry); 4 git error.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
from typing import NamedTuple

AGENTS = ".agents/skills"
CLAUDE = ".claude/skills"
REGULAR_MODES = frozenset({"100644", "100755"})
PUSH_ATTEMPTS = 3


class Pair(NamedTuple):
    left: str
    right: str
    single_file: bool  # one file at each path rather than a directory tree

    def other(self, side: str) -> str:
        return self.right if side == self.left else self.left

    def path(self, side: str, rel: str) -> str:
        """Repository path of rel on side; a single file's rel is ""."""
        return f"{side}/{rel}" if rel else side


PAIRS = (Pair(AGENTS, CLAUDE, False), Pair("AGENTS.md", "CLAUDE.md", True))


class Refused(Exception):
    """The pairs cannot be synced automatically; nothing was written."""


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


def tree_files(repo: str, commit: str, prefix: str, single_file: bool = False) -> dict:
    """{path below prefix: (mode, object id)} for every entry under prefix.

    With single_file, an entry at prefix itself is keyed "". Entries below
    prefix are still listed, so a directory where a file belongs can be refused.
    """
    out = git(repo, "ls-tree", "-r", "-z", "--full-tree", commit, "--", prefix)
    files = {}
    for record in out.split(b"\0"):
        if not record:
            continue
        meta, raw_path = record.split(b"\t", 1)
        mode, _kind, oid = decode(meta).split(" ")
        path = decode(raw_path)
        if single_file and path == prefix:
            files[""] = (mode, oid)
        elif path.startswith(prefix + "/"):
            files[path[len(prefix) + 1:]] = (mode, oid)
    return files


def find_base(repo: str, commits: list, pair: Pair):
    """Most recent of commits (newest first) where both sides of pair match."""
    query = "".join(f"{c}:{pair.left}\n{c}:{pair.right}\n" for c in commits)
    answers = decode(git(repo, "cat-file", "--batch-check=%(objectname)",
                         stdin=encode(query))).splitlines()
    for i, candidate in enumerate(commits):
        left, right = (None if line.endswith(" missing") else line
                       for line in answers[2 * i:2 * i + 2])
        if left != right:
            continue
        # A tree id covers its entries' modes; a blob id says nothing about
        # the file's own mode, so compare single files' entries as well.
        if pair.single_file and left is not None and (
                tree_files(repo, candidate, pair.left, True)
                != tree_files(repo, candidate, pair.right, True)):
            continue
        return candidate
    if git(repo, "rev-parse", "--is-shallow-repository").strip() == b"true":
        raise GitError(f"no commit where {pair.left} and {pair.right} match is in "
                       "the fetched history; fetch full history "
                       "(actions/checkout fetch-depth: 0)")
    # Never matched: compare against empty sides. A path on one side only is
    # copied; a path present on both sides with different content conflicts.
    return None


def plan(repo: str, commit: str):
    """Return (bases, head, changes, conflicts) for making every pair identical.

    bases maps each pair to its base commit or None; head maps each side to
    its files. A change is (pair, source side, path, entry), where entry None
    means delete; a conflict is (pair, path).
    """
    head = {side: tree_files(repo, commit, side, pair.single_file)
            for pair in PAIRS for side in (pair.left, pair.right)}
    unsupported = sorted(f"{pair.path(side, rel)} (git mode {mode})"
                         for pair in PAIRS for side in (pair.left, pair.right)
                         for rel, (mode, _oid) in head[side].items()
                         if mode not in REGULAR_MODES)
    if unsupported:
        raise Refused("only regular files can be synced; found:\n  "
                      + "\n  ".join(unsupported))
    directories = [side for pair in PAIRS if pair.single_file
                   for side in (pair.left, pair.right) if set(head[side]) - {""}]
    if directories:
        raise Refused(f"{' and '.join(directories)} must be a file, not a directory")
    commits = decode(git(repo, "rev-list", "--first-parent", commit)).split()
    bases, changes, conflicts = {}, [], []
    for pair in PAIRS:
        base = bases[pair] = find_base(repo, commits, pair)
        # Both sides were identical at the base, so either one gives the old state.
        old = tree_files(repo, base, pair.left, pair.single_file) if base else {}
        lefts, rights = head[pair.left], head[pair.right]
        for rel in sorted(set(lefts) | set(rights) | set(old)):
            left, right = lefts.get(rel), rights.get(rel)
            if left == right:
                continue
            left_changed, right_changed = left != old.get(rel), right != old.get(rel)
            if left_changed and not right_changed:
                changes.append((pair, pair.left, rel, left))
            elif right_changed and not left_changed:
                changes.append((pair, pair.right, rel, right))
            else:
                conflicts.append((pair, rel))
    for pair, source, _rel, entry in changes:
        if pair.single_file and entry is None:
            target = pair.other(source)
            raise Refused(f"{source} was deleted but {target} was not; restore "
                          f"{source}, or delete {target} too to stop syncing them")
    return bases, head, changes, conflicts


def describe(head: dict, changes) -> list:
    lines = []
    for pair, source, rel, entry in changes:
        target = pair.other(source)
        action = "delete" if entry is None else ("update" if rel in head[target] else "create")
        lines.append(f"{source} -> {target}: {action}" + (f" {rel}" if rel else ""))
    return lines


def report(bases, head, changes, conflicts) -> None:
    for line in describe(head, changes):
        print(line)
    if conflicts:
        for pair, rel in conflicts:
            since = bases[pair][:12] if bases[pair] else "the start of history"
            print(f"conflict {rel or pair.left}: changed differently in {pair.left} "
                  f"and {pair.right} since {since}", file=sys.stderr)
        raise Refused(f"{len(conflicts)} conflict(s). Make both copies of each file "
                      "identical (or revert one side) and push again.")


def make_commit(repo: str, parent: str, bases, head: dict, changes) -> str:
    """Create the sync commit on top of parent without touching index or worktree."""
    zero = "0" * len(parent)  # works for SHA-1 and SHA-256 repositories
    # --index-info itself drops entries that clash with a new file or directory
    # of the same name; listing removals first keeps the input unambiguous anyway.
    ordered = sorted(changes, key=lambda change: change[3] is not None)
    records = b"".join(
        encode(f"{entry[0] if entry else '0'} {entry[1] if entry else zero}"
               f"\t{pair.path(pair.other(source), rel)}") + b"\0"
        for pair, source, rel, entry in ordered)
    synced = [pair for pair in PAIRS if any(change[0] == pair for change in changes)]
    message = "\n".join(
        ["Sync " + "; ".join(f"{pair.left} <-> {pair.right}" for pair in synced), ""]
        + describe(head, changes) + [""]
        + [f"Base: {bases[pair] or 'none (the two sides never matched before)'}"
           f" ({pair.left} <-> {pair.right})" for pair in synced]
        + [""])
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "GIT_INDEX_FILE": os.path.join(tmp, "index")}
        git(repo, "read-tree", parent, env=env)
        git(repo, "update-index", "-z", "--index-info", stdin=records, env=env)
        tree = decode(git(repo, "write-tree", env=env)).strip()
    return decode(git(repo, "commit-tree", tree, "-p", parent,
                      stdin=encode(message))).strip()


def check(repo: str, rev: str) -> int:
    bases, head, changes, conflicts = plan(repo, resolve(repo, rev))
    report(bases, head, changes, conflicts)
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
        bases, head, changes, conflicts = plan(repo, tip)
        report(bases, head, changes, conflicts)
        if not changes:
            print("sync-skills: in sync")
            return 0
        commit = make_commit(repo, tip, bases, head, changes)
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
        description="Keep .agents/skills and .claude/skills, and AGENTS.md and "
                    "CLAUDE.md, identical (both directions).")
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

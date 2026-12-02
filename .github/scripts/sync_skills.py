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

AGENTS = ".agents/skills"
CLAUDE = ".claude/skills"
# (left, right, single file rather than a directory tree)
PAIRS = ((AGENTS, CLAUDE, False), ("AGENTS.md", "CLAUDE.md", True))
REGULAR_MODES = frozenset({"100644", "100755"})
PUSH_ATTEMPTS = 3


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


def entries(repo: str, rev: str, *paths: str, recursive: bool = False) -> dict:
    """Read {path: (mode, object id)} directly from a commit or tree."""
    flags = ["-r"] if recursive else []
    out = git(repo, "ls-tree", "-z", "--full-tree", *flags, rev, "--", *paths)
    files = {}
    for record in filter(None, out.split(b"\0")):
        meta, raw_path = record.split(b"\t", 1)
        mode, _kind, oid = decode(meta).split(" ")
        files[decode(raw_path)] = (mode, oid)
    return files


def find_base(repo: str, commits: list, left: str, right: str):
    """First commit (newest first) with equal entries, including their modes."""
    for commit in commits:
        roots = entries(repo, commit, left, right)
        if roots.get(left) == roots.get(right):
            return commit
    if git(repo, "rev-parse", "--is-shallow-repository").strip() == b"true":
        raise GitError(f"no commit where {left} and {right} match is in "
                       "the fetched history; fetch full history "
                       "(actions/checkout fetch-depth: 0)")
    # No matching commit: every existing file counts as a new addition.
    return None


def full_path(side: str, rel: str) -> str:
    return f"{side}/{rel}" if rel else side


def read_side(repo: str, commit: str, side: str, single_file: bool) -> dict:
    """Read and validate one side; a single file uses the relative path ''."""
    root = entries(repo, commit, side).get(side)
    if root is None:
        return {}
    mode, oid = root
    if single_file:
        if mode == "040000":
            raise Refused(f"{side} must be a file, not a directory")
        files = {"": root}
    else:
        if mode != "040000":
            raise Refused(f"{side} must be a directory (git mode {mode})")
        files = entries(repo, oid, recursive=True)
    for rel, (mode, _oid) in files.items():
        if mode not in REGULAR_MODES:
            raise Refused(f"only regular files can be synced; found: "
                          f"{full_path(side, rel)} (git mode {mode})")
    return files


def changed_paths(repo: str, base, commit: str, side: str, files: dict) -> set:
    if base is None:
        return set(files)
    # Renames are a deletion plus an addition. NULs preserve arbitrary filenames.
    out = git(repo, "diff", "--name-only", "--no-renames", "--no-ext-diff", "-z",
              base, commit, "--", side)
    return {decode(path)[len(side) + 1:] for path in out.split(b"\0") if path}


def plan(repo: str, commit: str):
    """Validate all pairs, then return ({destination: entry or None}, message)."""
    commits = decode(git(repo, "rev-list", "--first-parent", commit)).split()
    changes, details = {}, []
    for left, right, single_file in PAIRS:
        left_files = read_side(repo, commit, left, single_file)
        right_files = read_side(repo, commit, right, single_file)
        base = find_base(repo, commits, left, right)
        left_changed = changed_paths(repo, base, commit, left, left_files)
        right_changed = changed_paths(repo, base, commit, right, right_files)

        conflicts = sorted(rel for rel in left_changed & right_changed
                           if left_files.get(rel) != right_files.get(rel))
        if conflicts:
            since = base[:12] if base else "the start of history"
            lines = [f"conflict {rel or left}: changed differently in {left} "
                     f"and {right} since {since}" for rel in conflicts]
            raise Refused("\n".join(lines) + f"\n{len(conflicts)} conflict(s). "
                          "Make both copies identical (or revert one side) and push again.")

        merged = {}
        for rel in sorted(left_files.keys() | right_files.keys()):
            left_entry, right_entry = left_files.get(rel), right_files.get(rel)
            if rel in left_changed:
                source, target, entry = left, right, left_entry
            else:
                source, target, entry = right, left, right_entry
            if entry is not None:
                merged[rel] = entry
            if left_entry == right_entry:
                continue
            if single_file and entry is None:
                raise Refused(f"{source} was deleted but {target} was not; restore "
                              f"{source}, or delete {target} too to stop syncing them")
            changes[full_path(target, rel)] = entry
            if entry is None:
                action = "delete"
            elif left_entry is None or right_entry is None:
                action = "create"
            else:
                action = "update"
            details.append(f"{source} -> {target}: {action}" + (f" {rel}" if rel else ""))

        # Independent additions can still clash: one side adds x, the other x/y.
        # Refuse before update-index could silently replace either of them.
        for rel in merged:
            parent = rel.rpartition("/")[0]
            while parent:
                if parent in merged:
                    raise Refused(f"file/directory conflict in {left} and {right}: {parent}")
                parent = parent.rpartition("/")[0]
        details.append(f"Base: {base or 'none (the two sides never matched before)'} "
                       f"({left} <-> {right})")
    return changes, "\n".join(["Sync mirrored agent files", "", *details, ""])


def make_commit(repo: str, parent: str, changes: dict, message: str) -> str:
    """Create the sync commit on top of parent without touching index or worktree."""
    zero = "0" * len(parent)  # works for SHA-1 and SHA-256 repositories
    # --index-info itself drops entries that clash with a new file or directory
    # of the same name; listing removals first keeps the input unambiguous anyway.
    ordered = sorted(changes.items(), key=lambda change: change[1] is not None)
    records = b"".join(
        encode(f"{entry[0] if entry else '0'} {entry[1] if entry else zero}"
               f"\t{path}") + b"\0"
        for path, entry in ordered)
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "GIT_INDEX_FILE": os.path.join(tmp, "index")}
        git(repo, "read-tree", parent, env=env)
        git(repo, "update-index", "-z", "--index-info", stdin=records, env=env)
        tree = decode(git(repo, "write-tree", env=env)).strip()
    return decode(git(repo, "commit-tree", tree, "-p", parent,
                      stdin=encode(message))).strip()


def check(repo: str, rev: str) -> int:
    changes, message = plan(repo, resolve(repo, rev))
    if not changes:
        print("sync-skills: in sync")
        return 0
    print(message, end="")
    print(f"sync-skills: {len(changes)} change(s) needed")
    return 1


def push(repo: str, remote: str, branch: str) -> int:
    ref = f"refs/heads/{branch}"
    for attempt in range(1, PUSH_ATTEMPTS + 1):
        git(repo, "fetch", "--quiet", "--no-tags", remote, ref)
        tip = resolve(repo, "FETCH_HEAD")
        changes, message = plan(repo, tip)
        if not changes:
            print("sync-skills: in sync")
            return 0
        print(message, end="")
        commit = make_commit(repo, tip, changes, message)
        try:
            # A normal push rejects a concurrent advance of the remote branch.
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

#!/usr/bin/env bash
# Keep .agents/skills <-> .claude/skills and AGENTS.md <-> CLAUDE.md identical.
# Compare the current Git snapshots only; no history or saved base is needed.
#
# Identical paths are left alone. A path present on both sides with different
# content or mode refuses the whole run. Files present on only one side are
# copied to the other. Edit existing files on both sides, and delete on BOTH
# sides: a one-sided deletion is restored. Renames follow the same rule.
#
# Only regular files (100644/100755) are supported. Symlinks, submodules and
# file/directory collisions are refused, including when both sides match.
# All checks finish before committing. Exact blobs and modes are copied using
# a temporary Git index; the working tree and real index are never changed.
#
# Exit codes: 0 in sync or pushed; 1 sync needed (check mode); 2 usage error;
# 3 refused, nothing written; 4 Git/shell error. Requires Bash 4+ and Git.
set -Eeuo pipefail
export LC_ALL=C
trap 'echo "sync-skills: Git/shell command failed at line $LINENO" >&2; exit 4' ERR

usage() {
    echo 'Usage: sync_skills.sh [--repo DIR] [--rev COMMIT | --push BRANCH] [--remote NAME]'
    exit "$1"
}

refuse() {
    printf 'sync-skills: refused, nothing written: %s\n' "$*" >&2
    exit 3
}

repo=. remote=origin rev=HEAD branch= selected=
while (($#)); do
    case "$1" in
        --help|-h) usage 0 ;;
        --repo|--remote|--rev|--push)
            (($# >= 2)) || usage 2
            case "$1" in
                --repo) repo=$2 ;;
                --remote) remote=$2 ;;
                --rev|--push)
                    [[ -z $selected && -n $2 ]] || usage 2
                    selected=$1
                    if [[ $1 == --rev ]]; then rev=$2; else branch=$2; fi ;;
            esac
            shift 2 ;;
        *) usage 2 ;;
    esac
done
cd -- "$repo"
cd -- "$(git rev-parse --show-toplevel)"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
empty_tree=$(git hash-object -t tree --stdin </dev/null)
declare -A entries

copy_file() {
    local source=$1 target=$2 parent=$2
    # A missing file can still collide with an existing directory or ancestor.
    [[ -z ${entries[$target]-} ]] || refuse "file/directory conflict: $target"
    while [[ $parent == */* ]]; do
        parent=${parent%/*}
        [[ -z ${entries[$parent]-} || ${entries[$parent]} == 040000\ * ]] ||
            refuse "file/directory conflict: $parent"
    done
    printf '%s\t%s\0' "${entries[$source]}" "$target" >> "$tmp/changes"
    printf '%q -> %q\n' "$source" "$target" >> "$tmp/message"
    copies=$((copies + 1))
}

plan() {
    local record meta path mode kind oid left right status
    entries=() copies=0
    : > "$tmp/changes"
    printf 'Sync mirrored agent files\n\n' > "$tmp/message"
    # Include directories so that invalid roots and file/directory clashes
    # cannot be hidden by recursive file listings or update-index replacements.
    git ls-tree -r -t -z "$tip" -- .agents .claude AGENTS.md CLAUDE.md > "$tmp/entries"
    while IFS= read -r -d '' record; do
        meta=${record%%$'\t'*}
        path=${record#*$'\t'}
        read -r mode kind oid <<< "$meta"
        entries["$path"]="$mode $oid"
        case "$path" in
            .agents|.claude|.agents/skills|.claude/skills)
                [[ $mode == 040000 ]] || refuse "$path must be a directory (git mode $mode)" ;;
            AGENTS.md|CLAUDE.md)
                [[ $mode != 040000 ]] || refuse "$path must be a file, not a directory"
                [[ $mode == 100644 || $mode == 100755 ]] ||
                    refuse "only regular files can be synced: $path (git mode $mode)" ;;
            .agents/skills/*|.claude/skills/*)
                [[ $mode == 040000 || $mode == 100644 || $mode == 100755 ]] ||
                    refuse "only regular files can be synced: $path (git mode $mode)" ;;
        esac
    done < "$tmp/entries"

    left=${entries[.agents/skills]-"040000 $empty_tree"}
    right=${entries[.claude/skills]-"040000 $empty_tree"}
    git diff --raw --no-abbrev --no-renames --no-ext-diff -z \
        "${left#* }" "${right#* }" -- > "$tmp/diff"
    while IFS= read -r -d '' meta; do
        IFS= read -r -d '' path
        status=${meta##* }
        case "$status" in
            A) copy_file ".claude/skills/$path" ".agents/skills/$path" ;;
            D) copy_file ".agents/skills/$path" ".claude/skills/$path" ;;
            *) refuse "conflict $path: present on both sides with different content or mode" ;;
        esac
    done < "$tmp/diff"

    left=${entries[AGENTS.md]-} right=${entries[CLAUDE.md]-}
    if [[ $left != "$right" ]]; then
        if [[ -z $left ]]; then
            copy_file CLAUDE.md AGENTS.md
        elif [[ -z $right ]]; then
            copy_file AGENTS.md CLAUDE.md
        else
            refuse 'conflict AGENTS.md / CLAUDE.md: different content or mode'
        fi
    fi
}

for attempt in 1 2 3; do
    if [[ -n $branch ]]; then
        git fetch --quiet --no-tags -- "$remote" "refs/heads/$branch"
        rev=FETCH_HEAD
    fi
    tip=$(git rev-parse --verify --end-of-options "$rev^{commit}")
    plan
    if ((copies == 0)); then
        echo 'sync-skills: in sync'
        exit 0
    fi
    cat "$tmp/message"
    if [[ -z $branch ]]; then
        echo "sync-skills: $copies file(s) to copy"
        exit 1
    fi

    export GIT_INDEX_FILE="$tmp/index"
    git read-tree "$tip"
    git update-index -z --index-info < "$tmp/changes"
    tree=$(git write-tree)
    commit=$(git commit-tree "$tree" -p "$tip" < "$tmp/message")
    if git push --quiet -- "$remote" "$commit:refs/heads/$branch"; then
        echo "sync-skills: pushed $commit to $branch"
        exit 0
    fi
    echo "sync-skills: push attempt $attempt rejected; fetching again" >&2
done
echo 'sync-skills: gave up after 3 attempts' >&2
exit 4

---
name: historical-failure-analysis
description: "Use before substantive changes to, or reviews of, kernel-facing, unsafe, security, concurrency, async, IPC or major public-API code: research prior Rust, Linux and PTY defects, apply the lessons and record them in knowledge/. For a dependency upgrade, rust-dependency-engineering reads the release notes first; load this skill too if they show kernel-facing, unsafe or security changes. Not for routine edits."
---

# Historical failure analysis

## Scope

Owns researching prior defects, for changes and for reviews, and maintaining knowledge/ entries. Applying a lesson in code belongs to the relevant specialist skill.

## Method

1. Start with [knowledge/README.md](../../../knowledge/README.md). Identify APIs, failure classes, actual dependency versions, kernel version/configuration and target; read relevant entries only.
2. Search upstream open and closed issues, PRs, fixing commits, regression tests, release notes and advisories. Rust: RustSec, Reference, Nomicon and pinned crate source. Linux: man-pages, kernel git history, CVE records, kernel docs, syzbot. PTY: rustix-openpty, pty-process, portable-pty, rust-pty, relevant runtimes and consumers.
3. Read the original report and patch where available. Determine mechanism, affected/fixed versions, trigger and assumptions. An advisory does not prove a pinned version is affected; an issue report does not establish a root cause.
4. Map relevant findings to a local invariant, prevention rule and proposed regression fixture. Exclude unrelated issues with a reason. Prefer reusing existing fixes or contributing upstream over duplication.
5. Classify findings as documented pitfall, confirmed defect, observed behavior or unverified report. Reproduce only with safe, bounded, authorized isolated fixtures; never run arbitrary downloaded PoCs or attack live hosts.
6. Add/update durable entries using the knowledge index schema: source, classification, versions, mechanism, prevention, verification and limitations. Do not invent CVE IDs, fixes or roadmaps.

## Verification

Cite relevant evidence in the PR; if no relevant incident is found, describe the bounded search and gaps. Distinguish prevention tests from actual defect reproduction. Link implemented regression tests when available. A historical defect elsewhere is not automatically a defect in strict-pty.

For Linux confinement and tracing changes, consult [security history](../../../knowledge/linux-security.md), original LSM/runtime documentation, advisory records and applicable fixing commits; distinguish configuration defects, kernel bugs and library bugs.

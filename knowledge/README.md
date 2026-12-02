# Historical engineering knowledge

A starting corpus shared by strict-pty and pty-conformance, not an exhaustive advisory survey or proof that either project has a vulnerability. Proposed tests are not implemented or run.

| Domain | File |
|---|---|
| Rust | [rust.md](rust.md) |
| Linux | [linux.md](linux.md) |
| PTY | [pty.md](pty.md) |
| Linux security and tracing | [linux-security.md](linux-security.md) |

## Entry format

Stable ID and title; classification (documented pitfall, confirmed defect, observed behavior, unverified report); platform/affected and fixed versions when known; incorrect assumption, mechanism and impact; prevention rule; proposed verification and limitations; original source and fixing commit where available.

IDs are `<PREFIX>-<NNN>`, with one prefix per file: LINUX (linux.md), PTY (pty.md), RUST (rust.md) and SEC (linux-security.md). Numbers run in order within a file and are never reused; the topic belongs in the title. Renamed on 2026-12-01: LINUX-FD-001 to LINUX-FD-003, LINUX-PTY-004 and LINUX-IPC-005 became LINUX-001 to LINUX-005, and LINUX-SEC-001 to LINUX-SEC-006 became SEC-001 to SEC-006.

## Maintenance

Read actual sources and pinned versions. Do not infer root causes from issue symptoms, or universal ABI promises from observations. Update entries when evidence changes; link implemented tests and distinguish preventive regressions from actual defect reproduction. Never run arbitrary downloaded PoCs. Use [historical-failure-analysis](../.agents/skills/historical-failure-analysis/SKILL.md) for substantive changes.

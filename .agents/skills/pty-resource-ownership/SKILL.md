---
name: pty-resource-ownership
description: "Use for PTY descriptors from acquisition to release: CLOEXEC and NOCTTY at acquisition, validating and typing adopted descriptors, opening or reopening the peer (TIOCGPTPEER rather than a path), duplication and shared status flags such as O_NONBLOCK, SCM_RIGHTS transfer, leaks and cleanup. Not for terminal settings (pty-terminal-semantics) or who may send descriptors (systems-security-engineering)."
---

# PTY resource ownership

## Scope

Owns PTY descriptors from acquisition to release: flags, adoption and validation, opening or reopening the peer, duplication, transfer and cleanup. Terminal behavior is pty-terminal-semantics; who may send or receive a descriptor is systems-security-engineering; I/O across peer close and reopen is pty-io-correctness.

## Method

- Trace ownership across acquisition, partial failure, transfer and Drop. Distinguish descriptor number, descriptor flags, open file description/status flags and terminal object. Prefer OwnedFd/BorrowedFd.
- Request atomic CLOEXEC on acquisition, duplication and receipt when required; O_NOCTTY where unintended controlling-terminal acquisition must be prevented. A later fcntl cannot fix an inheritance race.
- For strict allocation prefer descriptor-based TIOCGPTPEER; reject prohibited path fallback.
- Validate an adopted descriptor with read-only checks before giving it a type, and close it on rejection (LINUX-007). fstat must show a character device: 5:2 for a Unix98 master, major 136–143 for a slave, never the legacy BSD majors 2 and 3 (pts(4), devices.txt). Confirm a master with ptsname(3), which fails with ENOTTY otherwise, or with the read-only TIOCGPKT or TIOCGPTLCK (master-only in the Linux 7.3.7 source). Read the access mode with fcntl(F_GETFL) & O_ACCMODE.
- To prove a slave belongs to a given master, compare its (st_dev, st_ino) with a slave opened from that master by TIOCGPTPEER with O_NOCTTY|O_CLOEXEC, then close that probe. Equal indices, ptsname results or TIOCGDEV values prove nothing, because each devpts instance numbers its PTYs independently. No check establishes provenance or exclusive ownership; document that limit.
- Bound ancillary receipt; use MSG_CMSG_CLOEXEC where supported, check truncation/count/framing and release every received owned FD on rejection. IPC peer authorization belongs to the application/broker.
- SCM_RIGHTS transfers a reference, not proof of exclusivity. Specify sender/receiver obligations, shared O_NONBLOCK and reactor deregistration before handover.
- Never blindly retry close on Linux. Avoid FD reuse races, double-close and leaked slave references; preserve the primary error.

## Verification

Use isolated exec inheritance checks, wrong endpoint fixtures, malformed ancillary messages, failure injection and controlled FD-count deltas. Test aliases and interrupted transfer. See [Linux](../historical-failure-analysis/knowledge/linux.md) and [PTY](../historical-failure-analysis/knowledge/pty.md) pitfalls.

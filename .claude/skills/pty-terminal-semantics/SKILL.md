---
name: pty-terminal-semantics
description: "Use for terminal behavior: the allocation sequence (ptmx, grant, unlock), termios, raw and canonical modes, echo, line discipline, window size, sessions, controlling terminals and terminal ioctls. Not for opening the peer or the descriptors' flags, adoption or transfer (pty-resource-ownership)."
---

# PTY terminal semantics

## Scope

Owns terminal behavior: the allocation sequence, termios, line discipline, window size, sessions and controlling terminals. Opening the peer and the descriptors involved belong to pty-resource-ownership.

## Method

- Distinguish TTY, master/slave, emulator, session and process group; identify endpoint and authority required for an operation.
- Establish ptmx/devpts acquisition, grant/unlock, flags and peer opening on the target ABI. Linux/BSD semantics are not interchangeable.
- Treat termios as shared state. Account for canonical editing, echo, signals, VMIN/VTIME, flow control, transformations and flushing. Preserve unspecified flags for edits; document full replacement.
- Validate window-size field widths and SIGWINCH side effects. Do not unintentionally acquire/steal a controlling terminal. Review authority-bearing ioctls such as TIOCSTI; no exposure without need.
- Expose primitives, not process spawning or session policy. If packet mode is supported, distinguish framing from payload and do not claim to observe every external change.

## Verification

Use fresh PTYs and isolated helper sessions, known terminal settings and explicit synchronization. Test raw/canonical behavior, transformations, resize and unintended controlling-terminal acquisition. See [PTY pitfalls](../historical-failure-analysis/knowledge/pty.md) and https://man7.org/linux/man-pages/man3/termios.3.html.

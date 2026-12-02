---
name: pty-io-correctness
description: "Use for reading and writing PTY endpoints: blocking and nonblocking modes, short reads and writes, interpreting EINTR, EAGAIN, EIO, EOF and hangup from reads and writes, I/O across peer close and reopen, poll readiness, buffering, backpressure and drain, and what a blocked read or write observes when its descriptor is closed. Not for reactor integration (rust-async-engineering)."
---

# PTY I/O correctness

## Scope

Owns reading and writing PTY endpoints in the core: progress, errors, EOF and hangup, readiness, backpressure, and what each read or write observes during teardown. Reactor integration is rust-async-engineering; the order of teardown steps is systems-reliability-engineering.

## Method

- Define direction, endpoint, terminal settings, buffering, progress and error mapping. PTY I/O is a byte stream with possible line-discipline transformations, not a message channel.
- Track partial progress; handle EINTR according to the exact operation and WouldBlock as temporary. Interpret zero-byte results in context. Never blanket-retry errors.
- Linux master EIO/hangup is not automatically permanent EOF: buffered output may remain and a peer may reopen. Process termination is distinct from endpoint closure.
- Readiness is not guaranteed progress. Define drain/close/reopen policy and avoid spinning on repeated HUP/EIO or stale readiness.
- Closing a descriptor does not wake a read or write blocked on it in another thread; the call can still complete afterwards (close(2), LINUX-006). Make the blocked call return through an explicit wakeup before releasing the descriptor.
- Bound library-owned buffering and work budgets where introduced. Explain cancellation and accepted bytes; no unconditional losslessness claims across flush, transformation or termination.
- Keep bytes as bytes and use caller buffers where practical. Do not implicitly decode/log terminal contents.

## Verification

Test both endpoints, deliberate raw/nonraw modes, partial I/O, empty nonblocking reads, controlled peer close/reopen, slow consumer and final-output drain. Use explicit barriers, bounded deadlines and isolated helpers. Compare exact bytes only under justified conditions. See [PTY pitfalls](../historical-failure-analysis/knowledge/pty.md).

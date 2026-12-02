---
name: rust-concurrency
description: "Use when state or descriptors are shared across threads or tasks, including async adapters on multithreaded runtimes: locks, atomics, memory ordering, Send/Sync, races, lock-free or wait-free designs, and concurrent close, read, resize or teardown."
---

# Rust concurrency

## Scope

Owns state and descriptors shared across threads or tasks: synchronization, ordering, races and concurrent teardown. Single-threaded lifecycle is systems-reliability-engineering.

## Method

- Identify shared memory versus shared kernel objects. Specify owners, synchronization boundaries, allowed interleavings, ordering, progress and shutdown; FD aliases may share status flags.
- Start with single ownership or simple mutex/channel coordination. Establish lock order; avoid holding locks while blocking/awaiting without a reason. Design cancellation and shutdown wakeups.
- Derive atomic memory ordering from happens-before requirements, not guesses. Understand ABA, reclamation, linearization, starvation, false sharing and progress guarantees.
- Lock-free or wait-free designs require measured need, a correctness/reclamation argument and comparison to simpler synchronization. Do not implement custom queues merely for convenience.
- Analyze close/read/resize/transfer races. Avoid raw FD reuse and do not assume Rust borrowing excludes aliases outside the process. A close does not wake a read blocked in another thread (LINUX-006).

## Verification

Use barriers/channels, bounded deadlines, stress and controlled schedules. Loom explores modeled userspace interleavings, not real Linux PTY/epoll behavior. Test actual kernel races separately; use TSan where supported. Report untested interleavings, leaks, deadlocks and starvation. Consult historical-failure-analysis.

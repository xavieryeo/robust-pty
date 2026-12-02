---
name: rust-async-engineering
description: "Use for the optional async adapters: Tokio, futures, AsyncFd, reactor registration and readiness, wakers, cancellation, split I/O and handover. Keeps async out of the core. Not for the core's blocking or nonblocking I/O rules (pty-io-correctness)."
---

# Rust async engineering

## Scope

Owns the optional async adapters and their reactor contract. The core's I/O rules are pty-io-correctness; sharing across threads or tasks is rust-concurrency.

## Method

- Establish why async is needed. Keep adapters optional; understand polling, wakers, Pin, blocking boundaries and executor starvation.
- Read pinned reactor contracts and advisories. Register a stable owned descriptor in nonblocking mode; account for aliases and ensure deregistration precedes release/handover. Do not register externally mutable FD identity without justified I/O safety.
- Readiness is a hint. Follow documented try_io/guard semantics, clearing readiness on actual WouldBlock as required. Avoid spinning on EIO/HUP and specify reopen policy.
- Specify cancellation at each await: bytes accepted, partial progress, buffering, ownership and cleanup. Canceling a future does not undo syscalls; never retry a canceled write_all as though nothing was written.
- Bound queues/tasks; avoid blocking runtime workers. Do not introduce unsafe Pin manipulation for ergonomics. Do not silently change shared O_NONBLOCK.

## Verification

Test false readiness, partial I/O, cancellation, slow consumers, peer close/reopen, reactor teardown and transfer. Exercise single/multithread runtimes when supported; measure idle CPU. Consult the AsyncFd documentation for the pinned Tokio version (https://docs.rs/tokio/<version>/tokio/io/unix/struct.AsyncFd.html) and [Rust pitfalls](../historical-failure-analysis/knowledge/rust.md).

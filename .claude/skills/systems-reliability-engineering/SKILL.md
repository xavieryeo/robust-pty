---
name: systems-reliability-engineering
description: "Use when code has lifecycle states or several fallible steps: partial setup, teardown during I/O, retries, timeouts, resource exhaustion and RLIMIT_NOFILE, starvation and recovery, including in async adapters, lifecycle tests and stateful test sequences. Not for byte-level I/O rules (pty-io-correctness)."
---

# Systems reliability engineering

## Scope

Owns lifecycle, failure and resource-limit behavior: partial setup, teardown, retries, timeouts and recovery. Byte-level I/O rules are pty-io-correctness; cross-thread races are rust-concurrency.

## Method

- Specify lifecycle states and observations, including partial acquisition, temporary peer absence, explicit closure and errors. Do not infer process-tree status from PTY I/O.
- Enumerate each fallible step and resources already acquired. Prefer RAII, transactional setup where possible and primary error preservation; no ordinary failure panics.
- Define bounds on library-controlled queues, buffers, retries and concurrent work. Distinguish legitimate blocking from uncontrolled retry; don't promise bounds on external resources.
- Retry only when justified by operation semantics and progress conditions. Never blindly retry close or whole partial writes. Document timeout/cancellation effects.
- Distinguish unsupported, denied, temporarily unavailable, invalid, exhausted, peer lifecycle and other OS errors where relevant.

## Verification

Use isolated low RLIMIT_NOFILE helpers, fault injection, teardown during I/O, repeated allocation, slow peer and cancellation. Prefer resource deltas and explicit progress conditions to sleeps. Record limits; never exhaust shared global resources. Turn reproducible defects into regression tests.

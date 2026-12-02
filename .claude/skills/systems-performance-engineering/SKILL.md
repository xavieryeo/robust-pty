---
name: systems-performance-engineering
description: "Use for measuring or improving speed and resource use: benchmarks, profiling, throughput, latency, CPU, syscalls, wakeups, scalability, and memory (heap allocations, borrowed buffers, copies, layout, cache locality, zero-copy proposals). Not for allocating PTYs (pty-terminal-semantics)."
---

# Systems performance engineering

## Scope

Owns measuring and improving speed and resource use, including memory. Equivalent competitor adapters come from pty-conformance-testing.

## Method

- Define metric, hypothesis and simple correct baseline. Measure allocation latency, throughput, latency distributions, CPU, memory, FD deltas, syscalls and wakeups as relevant.
- Control kernel/host, terminal modes, payloads, transfer direction, concurrency, buffers, compiler profile, crate features and warmup/repetitions. Separate setup, steady state and teardown. Check byte integrity.
- Profile first. Remove unnecessary work, then avoidable copies/allocations, redundant syscalls/wakeups, contention and algorithmic overhead. Use time/perf/strace or allocation profiling as available; tracing can distort timing.
- Compare equivalent supported operations. Do not credit skipped checks or hidden adapter work. Never trade away correctness/security for speed without an explicitly approved requirements change.
- Bound loads, report variation/sample size and do not extrapolate a single environment. Retain an optimization only if the benefit justifies complexity.

## Memory and data paths

Apply to memory allocation, borrowed buffers, copies, layout, cache locality, zero-copy proposals and memory use.

- Trace data paths and identify allocations, initialization, copies, ownership transfers and retained memory. Distinguish kernel/user copies from avoidable userspace copies.
- Start with caller-provided buffers and bounded storage; avoid per-read allocation and arbitrary UTF-8 conversion. Validate initialized lengths and conversions.
- Consider vectored I/O only if supported and useful. Zero-copy is a property of a specific path, not a general promise. Do not assume splice or specialized kernel optimizations work with PTYs.
- Only optimize layout/cache locality for measured hot paths. Avoid custom allocators, buffer pools and unsafe tricks without evidence.
- Specify bounds and overload behavior for library-owned queues, distinguishing caller and kernel memory.
- Verify: Measure allocations, memory per session, throughput/tail latency and copies where observable against a simple equivalent baseline. Verify byte integrity, cancellation and resource bounds. Retain simpler code if benefit is unproven or negligible.

## Verification

Report: Hypothesis, baseline, environment, commands/workload, results, correctness checks, limitations and decision. Label unmeasured proposals. Zero-copy, lock-free and async are tools, not goals.

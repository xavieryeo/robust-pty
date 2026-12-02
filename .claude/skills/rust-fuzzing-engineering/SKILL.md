---
name: rust-fuzzing-engineering
description: "Use for generated and dynamic testing: property-based and stateful tests, cargo-fuzz, Miri, Loom, sanitizers and fault injection. When generated sequences run against real PTYs, also load pty-conformance-testing for kernel fixtures and oracles and systems-reliability-engineering for lifecycle sequences. Not for deciding what to test (software-testing-methodology)."
---

# Rust fuzzing engineering

## Scope

Owns generated and dynamic testing tools and their harnesses. Which tests to write is software-testing-methodology; kernel fixtures and oracles for sequences run against real PTYs come from pty-conformance-testing.

## Method

- Define invariant and failure model before choosing a tool. Use deterministic regressions for known defects, proptest for generated values/sequences and coverage-guided fuzzing for suitable parser/state logic.
- Generate bounded valid/invalid sequences of allocate, duplicate, configure, read, write, close and transfer. Maintain an independent ownership/state model; do not invent precise kernel state beyond observable contracts.
- Bound operations, bytes, FDs, helpers and runtime. Isolate kernel fixtures and reset/clean up each run. Never fuzz the host's controlling terminal or privileged global resources.
- Use Miri for supported Rust memory logic, Loom for modeled interleavings, ASan/TSan where appropriate and real kernel tests for PTY/IPC/ioctl behavior. None proves universal correctness.
- Preserve minimized failure, seed, versions, environment and reproduction command. Distinguish harness error from product defect; turn confirmed failures into regressions and knowledge entries.

## Verification

Ensure the oracle catches an intentional defect and the harness itself is bounded and leak-free. Report duration/iterations, scope, crash classification and untested paths. No claims of exhaustive fuzzing or absence of vulnerabilities.

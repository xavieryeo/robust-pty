---
name: software-testing-methodology
description: "Use when deciding what, when and how to test: test strategy, acceptance criteria, risk-based coverage, TDD/ATDD, oracle and fixture design, test effectiveness, nondeterministic or flaky tests, and whether testing is sufficient. Writing PTY contract tests: pty-conformance-testing; generated tests: rust-fuzzing-engineering; the pty-conformance suite's own strategy: load both this skill and pty-conformance-testing."
---

# Software testing methodology

## Scope

Determine what, why, when and how to test. Coordinate domain conformance, fuzzing, tracing and performance skills without duplicating their specialist instructions.

pty-conformance-testing owns PTY-specific contracts, profiles, adapters and result categories; rust-fuzzing-engineering owns generated testing methods and tools. The methodology skill selects and evaluates them; the conformance suite's own strategy is planned together with pty-conformance-testing. Do not use strict-pty as the oracle for competing libraries.

## Method

1. Establish the independent requirement, kernel/library contract, failure impact and scope. Distinguish documented guarantees, library claims, version-specific behavior, characterization and hypotheses.
2. Select a risk-based strategy and appropriate test level. Prefer specification-driven tests; use TDD/ATDD when expected behavior is known, exploration when it is not. Test pure Rust logic in isolation and real OS behavior against the kernel.
3. Select relevant design techniques (partitioning, boundaries, decision tables, state transitions, pairwise, model/property/metamorphic/differential testing, historical regressions and fault injection). Define test ID, oracle, prerequisites, fixture, expected result and cleanup before implementation.
4. Use small isolated fixtures, explicit synchronization, time/resource limits, known terminal settings and reproducible environment data. Preserve adapter fidelity and separate unsupported behavior from failures. Do not substitute arbitrary sleeps, excessive mocks or retries for deterministic evidence.

## Verification

- Challenge important tests with a known-bad fixture or meaningful mutation where practical. Assess requirements, invariants, error paths, transitions, concurrency, environment and historical defect coverage, not line count alone.
- Execute and report actual outcomes, skips, gaps and residual risk. Review necessity: further testing must meaningfully improve assurance; mandatory invariants cannot be waived for convenience.

## Technique notes

Read only the notes relevant to the task.

### Testing strategies
Use specification and risk-based testing as the default. Apply TDD/ATDD when expected behavior and acceptance criteria are known. Use exploratory characterization when kernel behavior is uncertain; do not promote observations to requirements without evidence. BDD can clarify consumer-visible scenarios; model-based testing helps lifecycle transitions. Select techniques by failure risk, not fashion. Avoid a fixed testing pyramid: test pure logic in isolation and OS semantics against a real kernel.

### Test design techniques
Use equivalence partitions (master/slave/socket/file), boundary values (buffer lengths, dimensions, limits), decision tables (policy × availability × permission), state transitions, pairwise combinations, error guessing from prior failures, property and metamorphic tests, differential testing, fault injection and regression tests. Verify assumptions for metamorphic byte-stream checks (e.g. raw mode, no flush, equivalent inputs). Pairwise coverage does not replace known high-risk interactions. Choose the smallest adequate set.

### Test oracle design
Define source, scope and expected observable result before implementation. Prefer applicable specifications, documented ABI, independent reference fixtures and invariants. Models and differential comparisons are evidence, not universal truth. Competing implementations may share a bug. Characterize undocumented behavior separately; do not require strict-pty semantics of another library unless it claims them. Check that the reference fixture and adapter do not silently transform the result.

### Coverage methodology
Track requirements, security/correctness invariants, failure paths, state transitions, concurrency interleavings, relevant historical defects and supported environments. Line/branch coverage can reveal missed paths but does not prove test quality. Mutation testing can assess detection of meaningful defects. No arbitrary universal coverage threshold; record critical untested obligations and rationale.

### Test fixture design
Use minimal independent fixtures, fresh PTYs, known terminal modes, synthetic bytes, isolated helpers, explicit synchronization and bounded deadlines. Clean up on all outcomes. Avoid mocking the kernel for claims about real kernel behavior; use targeted mocks for pure logic or fault-injection seams. Control environment, dependency versions, privilege and resource limits. Avoid changing host policy or exhausting shared resources.

### Test effectiveness
Challenge each critical oracle with a known-bad fixture or deliberate temporary mutation where practical. Verify failures are caused by the intended defect, not setup. Preserve failed runs and avoid retry-to-green. Check negative cases, adapter fidelity, isolation, resource cleanup and meaningful assertions. Mutation results support confidence but cannot prove exhaustive detection.

### Nondeterministic testing
Use barriers, channels and explicit state observations rather than arbitrary sleeps. Bound runs and record seeds, environment, interleaving evidence and failure artifacts. Distinguish reproducible deterministic cases, statistical stress and exploratory characterization. Investigate flakiness instead of masking with retries. Loom models userspace synchronization, not the Linux kernel; real-kernel testing remains necessary.

### Common testing pitfalls
Avoid circular oracles, assertions copied from implementation, unjustified sleeps, fixture side effects, uncontrolled resource usage, conflating unsupported with failure, coverage theater, differential majority voting and adapter normalization that hides bugs. Distinguish PASS, FAIL, UNSUPPORTED, SKIPPED and HARNESS_ERROR. A passing test is evidence for a bounded claim; document residual uncertainty.

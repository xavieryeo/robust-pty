---
name: pty-conformance-testing
description: "Use when implementing or testing PTY behavior that needs kernel-level tests, in strict-pty or the pty-conformance suite, including generated sequences run against real PTYs: contracts, kernel fixtures, competitor adapters (also for benchmarks), differential and regression tests, result categories and compatibility reports. Plan the conformance suite's own test strategy together with software-testing-methodology; other test strategy belongs to that skill."
---

# PTY conformance testing

## Scope

Owns kernel-level PTY tests in strict-pty and the pty-conformance suite, including generated sequences run against real PTYs: contracts, fixtures, competitor adapters, result categories and reports. Test strategy is software-testing-methodology, except that the conformance suite's own strategy uses both skills; generators and harness tools are rust-fuzzing-engineering.

## Method

1. Define test ID, requirement, applicable platform/profile, independent oracle, fixture, actions, expected outcome and cleanup. Classify as documented ABI, common library contract, implementation-specific claim or optional strict-security profile.
2. Use standards, Linux documentation and controlled raw-kernel fixtures where appropriate. Never use strict-pty or majority competitor output as the oracle.
3. Keep adapters minimal, transparent and capability-aware. Distinguish PASS, FAIL, UNSUPPORTED, SKIPPED, HARNESS_ERROR; document why. A library lacking an unclaimed optional feature is not a failure of common conformance.
4. Use fresh isolated helpers, explicit synchronization, synthetic data, deadlines and cleanup. Record kernel/arch, runtime, crate versions/features, terminal settings, limits and seed. Separate deterministic tests from statistical stress.
5. Include relevant success, wrong endpoint, inheritance, invalid adoption, failure/cleanup, partial I/O, transfer, peer closure/reopen and cancellation cases. Preserve test semantics across adapters.
6. Link applicable historical IDs to regressions. Do not mistake a kernel-specific observation for a universal requirement.

## Security environment profiles

Use linux-security-enforcement and linux-isolation-interoperability for restricted environment fixtures. Prioritize native unprivileged Linux, capability reductions, isolated FD limits, user/mount namespaces and seccomp denial. Add Landlock, SELinux/AppArmor, Bubblewrap and rootless OCI only when relevant; defer LXC/LXD, gVisor and microVM profiles until a concrete use case. This is an intended matrix, not implemented coverage. Verify actual enforcement, prerequisites, expected denials and cleanup; never require privileged or weakened host settings. A legitimate policy refusal can pass the intended contract. Use optional tracing for diagnosis, not as an arbitrary syscall-sequence oracle. Apply software-testing-methodology to test design and engineering-perspective-review to matrix growth.

## Verification

Check a known-bad or intentionally faulty fixture fails where practical. Report exact commands, counts, status and limitations; compare only equivalent supported workloads. Keep the oracle independent and do not bias scores toward strict-pty.

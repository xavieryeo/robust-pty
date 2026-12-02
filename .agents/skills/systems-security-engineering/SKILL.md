---
name: systems-security-engineering
description: "Use to set the threat model and security requirements: assets, adversaries, trust boundaries, authority carried by descriptors and IPC, least privilege, fail-closed behavior, hardening and sensitive data. Not for how a specific Linux control enforces policy (linux-security-enforcement)."
---

# Systems security engineering

## Scope

Owns the threat model and security requirements, including the authority that descriptors and IPC carry. How a specific Linux control enforces policy is linux-security-enforcement.

## Method

- Identify asset, adversary, authorization, trust boundary and assumed kernel/process trust. A PTY is a capability-bearing interface, not a sandbox.
- Derive concrete invariants: unintended inheritance, wrong peer, invalid adoption, unintended controlling terminal, leaks, unbounded queues and implicit capture.
- Prefer targeted controls: atomic CLOEXEC, O_NOCTTY when needed, descriptor-based peer allocation, typed ownership, bounded receipt and explicit errors. No unrelated hardening checklist theater.
- Distinguish FD validation from provenance/exclusivity. Authentication and authorization are application/broker responsibilities; IPC peer credentials alone do not authorize every transferred capability.
- Fail closed when a requested security requirement cannot be established. Document platform/policy constraints and separately authorized compatibility behavior. Preserve ordinary operational failures.
- Review unsafe code, dependency risk and diagnostic leakage. Avoid implicit terminal-content recording.

## Verification

Use positive/negative cases with observable effects, not just return codes; confirm cleanup and no unintended inheritance. Use authorized isolated restricted-environment tests without disabling protections. Report residual risks. No security claim without threat model and evidence.

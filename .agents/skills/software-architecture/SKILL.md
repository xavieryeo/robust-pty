---
name: software-architecture
description: "Use for structure: module layout, crate and feature boundaries such as optional adapters, dependency direction, compatibility and lifecycle governance, and hard-to-reverse structural decisions. Not for type-level API design (rust-idiomatic-engineering)."
---

# Software architecture

## Scope

Owns module and crate structure, feature boundaries, dependency direction and hard-to-reverse structural decisions. Type-level API design is rust-idiomatic-engineering.

## Method

- Use cohesion, information hiding, explicit contracts and dependency direction. Clean architecture informs boundaries rather than requiring layers; enterprise architecture contributes compatibility and lifecycle discipline, not service buses or DI containers.
- Identify the consumer, responsibility and data/resource flow. Keep allocation, terminal configuration and I/O separate from process spawning, containment, rendering and authorization.
- Keep runtime-specific adapters optional; keep the conformance oracle independent. Prefer concrete types before traits; add substitution boundaries only when needed, e.g. minimal competitor test adapters.
- Public contracts (ownership, errors, side effects, blocking, cancellation, platform support and Send/Sync expectations) are documented per rust-idiomatic-engineering. Avoid exposing implementation details that constrain future safe changes.
- Consider extension, replacement, deletion and testing cost. Record a short ADR for hard-to-reverse decisions only, including rejected simpler designs.

## Verification

Inspect dependency direction and feature graph; check core builds without adapter dependencies when code exists. Review consumer examples and capability boundaries. Confirm conformance adapters do not replace native behavior with strict-pty behavior. Do not create speculative layers or crates.

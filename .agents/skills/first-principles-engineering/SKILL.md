---
name: first-principles-engineering
description: "Use when designing something new, such as a public API, module, lifecycle or configuration option, and for nontrivial implementation unless it only follows a design already written down in the repository. Also use when adding abstractions or speculative features. Derives requirements and invariants from Rust and OS contracts and picks the simplest sufficient solution. Not for trivial edits."
---

# First-principles engineering

## Scope

Owns turning a need into stated requirements, invariants and the simplest sufficient design. Domain rules come from the specialist skills; whether the work is worth doing at all is engineering-perspective-review.

## Method

1. Define the externally observable requirement, consumer and non-goals. Identify the actual kernel object and trust boundary; separate what the OS does from what the library does.
2. Trace the simplest path: input, syscall, state transition, return value, ownership transfer, errors and cleanup. Identify platform and version assumptions.
3. Read primary documentation and pinned source; classify claims as specified, implementation-specific, observed or unverified. Apply historical-failure-analysis for relevant prior defects.
4. State falsifiable invariants and independent test oracles before coding. Identify at least one plausible counterexample for each consequential guarantee.
5. Compare reuse, direct composition and a new abstraction. Prefer the smallest adequate implementation; explain any rejected simpler alternative.
6. Use minimal isolated experiments when semantics are unclear. Do not convert an experiment into a universal ABI guarantee.

## Simplicity

Apply when adding or reviewing abstractions, configuration, dependencies, complexity or speculative features.

- State the concrete need. Try std and existing rustix APIs before wrappers; consider no change or upstream contribution.
- For each option, list the states, owners, failure paths, public options, copies, locks and dependencies it adds, and prefer the option that adds least for the same contract. Do not optimize LOC at the expense of clarity.
- Prefer explicit functions/enums, RAII, caller-provided buffers and single ownership where sufficient. Avoid macros, generics, dynamic dispatch, executors, pools and custom synchronization for elegance alone.
- Remove unnecessary code and configuration only after checking public contracts. Explain essential versus accidental complexity; never simplify away security checks or valid failure handling.
- Verify: Compare before/after contracts, error paths, tests and dependency footprint. Ask whether a new contributor can trace every resource from acquisition to release. Explain the trade-off of a consequential abstraction; do not enforce arbitrary LOC ceilings.

## PTY examples

- Allocation: trace ptmx, grant/unlock, peer opening, flags, failure and cleanup.
- Adoption: distinguish endpoint validation from identity, provenance and exclusive ownership.
- Conformance: derive the oracle from a contract rather than strict-pty or majority output of competitors.

## Verification

For substantive changes give the mechanism, invariants, evidence/version scope, selected design, alternative and tests. State unresolved facts; avoid philosophical boilerplate.

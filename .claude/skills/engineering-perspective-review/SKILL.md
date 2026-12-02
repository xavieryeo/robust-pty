---
name: engineering-perspective-review
description: "Use at major milestones, before taking on a substantial dependency, abstraction or scope expansion that the approved scope in AGENTS.md does not already cover, when an investigation runs long or returns diminish, and when deciding whether to build, reuse, defer or stop. Weighs necessity, proportionality and opportunity cost. Not for choosing how to build approved work (first-principles-engineering)."
---

# Engineering perspective review

## Scope

Prevent technically competent engineering from becoming strategically unnecessary engineering. Review ecosystem, product, architecture, feature and implementation, not only the current approach.

How to build work that is already justified belongs to first-principles-engineering. Work inside the approved scope in AGENTS.md needs this review only when it grows beyond that scope.

## Method

1. Restate original problem, actual consumer and requirement. Ask whether the problem still exists and what happens if nothing is done.
2. Identify evidence of value, smallest adequate solution, upstream alternatives, opportunity cost and ongoing maintenance.
3. Challenge speculative features, dependencies, abstractions, unmeasured optimization, security controls without threats, expanded test matrices without useful coverage, and research that will not change a decision. Do not excuse this skill collection from the same scrutiny.
4. Define next decision, evidence needed, completion criteria and stopping condition. Review again when scope changes or benefit diminishes. Prior investment is not justification for future work.
5. Recommend CONTINUE, SIMPLIFY, DEFER, REUSE, REMOVE or STOP. Explain evidence, trade-offs and reconsideration trigger; identify underengineering where warranted.

## Constraints

Never weaken required correctness or security merely to reduce effort. Distinguish essential and accidental complexity. Do not silently change approved requirements, abandon difficult necessary work or remove public functionality without authorization. Keep reviews proportional; no ceremony for trivial changes.

For strict-pty, ask whether a capability belongs in a PTY library and provides value beyond existing crates; prefer upstream improvements when adequate. For pty-conformance, verify meaningful independent contracts instead of prescribing a preferred implementation.

## Verification

Check that the recommendation states its evidence, trade-offs, next decision, stopping condition and reconsideration trigger, and weakens no required correctness or security guarantee.

Final question: if starting today with what we now know, would we still choose this work?

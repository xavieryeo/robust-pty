---
name: systems-observability
description: "Use when deciding which details errors, logs and events may carry: safe context such as the operation and errno, opt-in logs or tracing-crate events, lifecycle events, metrics, audit records and Debug output, keeping terminal content and secrets out of all of them. Not for an error type's structure (rust-idiomatic-engineering) or investigating OS behavior (linux-systems-tracing)."
---

# Systems observability

## Scope

Owns which details the projects expose in errors, logs and events, and keeping sensitive data out of them. An error type's structure is rust-idiomatic-engineering; investigating OS behavior with external tools is linux-systems-tracing.

## Method

- Start from the diagnostic question. Prefer a meaningful structured returned error or explicit metadata to a mandatory logging framework.
- Record operation, relevant errno, observation and safe context. Distinguish observed events from inferred peer/process state; a wrapper cannot observe every externally initiated change.
- Do not implicitly log terminal bytes, credentials, environment or command content. Review Debug and error paths. Use synthetic fixtures.
- Keep telemetry opt-in, lightweight and runtime-independent; no global logger initialization, unsolicited remote reporting or unbounded event queues. If introduced, document dropped-event/backpressure behavior.
- Measure instrumentation overhead. Diagnostics must not silently change security policy or ownership.

## Verification

Check error distinction and absence of synthetic canary secrets; ensure disabled instrumentation adds no unintended side effects. Verify metadata/reporting and any drop semantics. For conformance, record environment, seed, status and bounded diagnostics without substituting logs for an oracle.

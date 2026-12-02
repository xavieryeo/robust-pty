---
name: rust-idiomatic-engineering
description: "Use when writing or reviewing the shape of Rust code: types, borrowing and lifetimes, ownership in signatures, error type structure (variants, sources, errno preservation), traits, public signatures, Rustdoc contracts and SemVer. Not for which details an error may expose (systems-observability), module or crate layout (software-architecture), unsafe code (rust-soundness) or comment-only edits."
---

# Rust idiomatic engineering

## Scope

Owns Rust code shape: types, ownership in signatures, error type structure, traits and documented API contracts. Which details an error may expose is systems-observability; module and crate structure is software-architecture; unsafe code is rust-soundness.

## Method

- Trace each value and OS resource through ownership, borrowing, moves and Drop. Prefer OwnedFd, BorrowedFd, Result, Option and slices over custom equivalents.
- Use private fields and small validated constructors; distinct endpoint types should prevent concrete mistakes. Signatures must distinguish consuming and borrowing operations. Rust types do not prove external exclusivity.
- Prefer concrete types and standard traits where semantics match; avoid generic/lifetime complexity and needless cloning/interior mutability.
- Return useful errors retaining errno or error source. No unwrap/expect for ordinary resource, environment or input failures in library code. Drop must not panic or conceal the primary error.
- Document ownership, side effects, errors, blocking, cancellation, platform and thread-safety promises. Consider SemVer and MSRV for public API changes.

## Verification

Check std and pinned rustix contracts; add compile-fail examples if a type invariant merits them. Use actual kernel tests for kernel semantics. Run applicable cargo fmt --check, cargo check, clippy and tests once a Cargo project exists; report actual commands and results. Review [Rust I/O safety](https://doc.rust-lang.org/std/io/#io-safety).

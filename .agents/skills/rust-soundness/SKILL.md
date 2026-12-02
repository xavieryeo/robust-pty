---
name: rust-soundness
description: "Use whenever code adds or reviews unsafe: FFI, RawFd-to-OwnedFd conversion, MaybeUninit and uninitialized buffers, Pin, raw pointers, aliasing, unsafe Send/Sync impls, and safe APIs that rely on unsafe invariants."
---

# Rust soundness

## Scope

Owns every unsafe operation and the safe APIs built on it. Ordinary ownership and API shape are rust-idiomatic-engineering.

## Method

1. Prefer safe std/rustix APIs. Inventory unsafe operations, impls and FFI, including relevant dependency contracts; read the exact version.
2. Establish validity, initialization, alignment, provenance, aliasing, lifetimes, ABI, ownership and thread-safety preconditions as applicable. Prove safe callers cannot violate them; never manufacture references to uninitialized data.
3. Distinguish requested length, initialized bytes, return length, truncation and errors for syscall buffers. Check conversions before exposing bytes.
4. RawFd is not ownership. Construct OwnedFd only on legitimate ownership transfer; BorrowedFd must not outlive owner. Never create two owners of one descriptor number.
5. Treat Pin, Send/Sync, panic/unwind and partial initialization as proof obligations. Do not use tests as justification for an unsafe trait implementation.
6. Minimize unsafe scope. Add precise SAFETY comments, document caller obligations and review every safe entry point. Reject an unsafe operation with unresolved preconditions.

## Verification

Read Rust Reference, Nomicon, std I/O safety and [Rust pitfalls](../historical-failure-analysis/knowledge/rust.md). Use Miri for supported userspace logic, sanitizers where appropriate and real kernel tests for OS interactions. A passing run is not proof of soundness.

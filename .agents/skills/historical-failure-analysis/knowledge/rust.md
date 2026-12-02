# Rust historical failures and pitfalls

## RUST-001 — Double-owning a raw FD

Documented I/O safety pitfall; applies to Unix descriptor ownership. A descriptor number does not convey ownership. An unjustified OwnedFd conversion can close someone else's resource or create double-close/reuse races. Use OwnedFd/BorrowedFd; raw ownership conversion requires genuine transfer. Verify legitimate transfer and wrong-type owned adoption fixtures; do not deliberately invoke UB in ordinary tests.

Sources: https://doc.rust-lang.org/std/io/#io-safety ; https://doc.rust-lang.org/std/os/fd/struct.OwnedFd.html

## RUST-002 — Pinned I/O recombination defect

Confirmed historical defect, RUSTSEC-2023-0005; Tokio io-util and certain !Unpin types. ReadHalf::unsplit could violate Pin guarantees. Splitting an object does not make it safe to move a pinned inner value. Check the advisory for exact patched ranges, use maintained abstractions and review all safe entry points. Proposed verification: advisory check, supported split lifecycle, soundness review and Miri for supported logic. Passing tests cannot prove soundness.

Source: https://rustsec.org/advisories/RUSTSEC-2023-0005.html

## RUST-003 — Readiness is not successful I/O

Documented async pitfall; Tokio AsyncFd, verify pinned version. Readiness can be stale/false-positive and the next syscall may return WouldBlock. Incorrect clearing/retry may hang or spin. Use documented guard/try_io semantics and stable owned nonblocking descriptor. Test controlled contention, WouldBlock, HUP, teardown and idle CPU.

Source: https://docs.rs/tokio/<version>/tokio/io/unix/struct.AsyncFd.html

## RUST-004 — Returned length does not always equal initialized length

General soundness pitfall, not a claim about a particular vulnerable crate. Foreign APIs may report required capacity or truncation rather than initialized bytes. Exposing unwritten MaybeUninit memory is unsound. Check exact operation, initialized range and conversions; prefer safe wrappers. Test boundaries/errors/truncation, use Miri where supported and real kernel fixtures for syscall wrappers.

Sources: https://doc.rust-lang.org/std/mem/union.MaybeUninit.html ; https://doc.rust-lang.org/reference/behavior-considered-undefined.html

## RUST-005 — Cancellation is not rollback

Documented async API pitfall; check exact API/version. Dropping a future stops further polling but may leave prior effects. A canceled multi-write can have transferred bytes; retrying the whole payload duplicates data. Define progress and cancellation contracts; test cancellation after controlled partial write against independent accepted-byte count.

Source: https://docs.rs/tokio/<version>/tokio/io/trait.AsyncWriteExt.html

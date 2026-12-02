---
name: linux-kernel-semantics
description: "Use for the Linux kernel contract beneath an operation: syscalls, ioctls, what an errno means for a given call (such as unsupported versus denied), ABI and kernel-version differences, devpts and namespace behavior, and signals. Not for what PTY reads and writes return (pty-io-correctness), terminal behavior (pty-terminal-semantics) or descriptor lifecycle (pty-resource-ownership)."
---

# Linux kernel semantics

## Scope

Owns the kernel contract under an operation: syscall and ioctl behavior, what an errno means for a call, ABI and version differences, devpts and namespace semantics. What PTY reads and writes return is pty-io-correctness; terminal behavior is pty-terminal-semantics; descriptor lifecycle is pty-resource-ownership.

## Method

- Identify actual kernel object versus userspace FD. Read relevant POSIX/Linux ABI documentation and syscall preconditions, side effects, errors and lifetimes; inspect versioned kernel source for implementation details.
- Separate ABI promises from current implementation and observations. Record kernel, architecture/config, libc/raw syscall backend, mount/user namespace, policy and resource limits.
- Prefer safe rustix operations. Check flags and availability; errno alone may not separate unsupported operation from policy denial. Fail closed on unmet strict guarantees.
- Understand ptmx/devpts peer resolution, job control, terminal signals and line discipline before wrapping. Keep process spawning outside the PTY core.
- Use fresh PTYs and isolated helpers for experiments, never the user's terminal or global sysctls/mounts. Do not assume privileged CI reproduces unprivileged behavior.

## Verification

Create minimal bounded real-kernel probes, independent expected results and cleanup. Record conditions and distinguish unsupported platforms/features. See [Linux pitfalls](../historical-failure-analysis/knowledge/linux.md), https://man7.org/linux/man-pages/ and https://docs.kernel.org/.

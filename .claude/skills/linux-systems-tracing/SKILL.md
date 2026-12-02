---
name: linux-systems-tracing
description: "Use to investigate what actually happens at runtime (syscalls, descriptors, kernel, scheduling or security decisions) with procfs, strace, ptrace, perf, ftrace, eBPF, audit or debuggers. Not for instrumentation the library emits (systems-observability)."
---

# Linux systems tracing

## Scope

Observe what happens at the OS boundary without unnecessary production instrumentation. Use the simplest adequate observation mechanism, not the most powerful tool available.

What the library itself reports is systems-observability.

## Method

1. State the hypothesis, expected observable evidence and alternative explanations. Select the observation layer: process/FD state, syscall, userspace, kernel, scheduling or enforcement.
2. Prefer /proc and a small strace fixture before perf, ftrace or eBPF. Check tool/kernel versions, permissions, filtering, target identity and resource limits. Do not silently relax security controls or attach to unrelated processes.
3. Capture bounded synthetic workloads, only relevant events, and safe metadata. Correlate FD lifecycle and error returns; never treat descriptor numbers as permanent identities. Avoid capturing terminal contents or secrets.
4. Interpret timing, signals, privilege transitions, lost events, sampling, incomplete coverage and trace-induced races. A single successful syscall or missing trace event is not proof of an invariant.
5. Cross-validate with independent behavioral tests and untraced execution. Use tracing as optional diagnostic evidence in pty-conformance; do not require a specific syscall sequence unless a documented guarantee actually requires it. Keep tracing dependencies out of strict-pty.

## Verification

Record hypothesis, scoped commands, environment, key observations, limitations and independent verification. Preserve a minimal regression for confirmed defects; never claim unperformed traces.

## Tool notes

Read only the notes relevant to the task.

### procfs and descriptor inspection
Use /proc/PID/fd, fdinfo, status and limits or lsof to answer scoped questions about descriptors, flags, process state and resource use. Handle permission errors, PID/FD reuse and non-atomic snapshots; correlate identity and lifetime instead of treating integer FDs as stable identifiers. Inspect only authorized fixtures.
Source: https://man7.org/linux/man-pages/man5/proc.5.html

### strace
Start with a small synthetic fixture and filtered syscall capture. Inspect open/close, ioctl, fcntl, duplication, sendmsg/recvmsg, read/write and readiness when relevant. Use timestamps, return values, errno, child following and descriptor decoding only as needed. Tracing can expose payloads and alter timing; never trace real secrets. Verify untraced behavior independently.
Source: https://strace.io/

### ptrace
Understand stop/resume, signals, per-thread tracing, permission checks and the implications of attaching or tracing exec transitions. Yama and other policies may deny access. Do not change host policy or assume tracing is observationally neutral; prefer child fixtures over attachment to existing unrelated processes.
Sources: https://man7.org/linux/man-pages/man2/ptrace.2.html ; https://docs.kernel.org/admin-guide/LSM/Yama.html

### perf and perf trace
Use perf stat/report or perf trace for scoped counters, scheduling and syscall events. Choose metrics based on the hypothesis, record access restrictions and event availability, and separate traced/profiled runs from benchmark timing. Account for sampling, multiplexing, lost events and permissions.
Sources: https://perf.wiki.kernel.org/ ; https://man7.org/linux/man-pages/man1/perf-stat.1.html

### ftrace and trace-cmd
Use tracepoints or narrow function tracing only when userspace evidence is insufficient. Kernel internal function names and configuration are version-dependent. Record event filters, buffer losses, overhead and trace ownership; do not enable global tracing on a shared host without authorization.
Source: https://docs.kernel.org/trace/ftrace.html

### eBPF and bpftrace
Use an existing tracepoint and narrowly scoped probe before dynamic instrumentation. Understand privilege, verifier, attach point, kernel version, event loss and sensitive data implications. Avoid writing an eBPF subsystem for the library. Run only on authorized test infrastructure; verify findings without probes.
Sources: https://docs.kernel.org/bpf/ ; https://bpftrace.org/docs/

### Tracepoints and probes
Tracepoints expose selected events; kprobes observe kernel functions and uprobes userspace addresses/symbols. They do not guarantee complete semantic coverage or stable internal function names. Check target symbols, version, event loss, filtering and observer overhead.
Sources: https://docs.kernel.org/trace/ ; https://docs.kernel.org/trace/kprobes.html

### Linux Audit and LSM diagnostics
Correlate syscall results with available audit, SELinux AVC or AppArmor denial records. A missing record does not prove access was allowed or a control inactive; audit configuration, rate limits and loss matter. Do not modify security or audit policy merely to investigate. Avoid collecting unrelated user data.
Source: https://github.com/linux-audit/audit-userspace

### Userspace debugging
Use GDB/LLDB for controlled stack/state inspection, ltrace for applicable dynamic library calls and rr where supported for reproducible debugging. Static linking, inlining, direct syscalls, platform limitations and observer effects constrain results. Do not collect unrelated memory or credentials. Reproduce fixes outside the debugger.
Sources: https://sourceware.org/gdb/documentation/ ; https://lldb.llvm.org/ ; https://rr-project.org/

### Tracing pitfalls
A trace is a scoped observation, not an ABI guarantee or proof of absence. Account for altered scheduling, signal behavior, FD/PID reuse, missing events, kernel/config changes, decoding mistakes and trace overhead. Capture synthetic data only. Cross-check with behavioral tests, source and untraced runs. Keep tracing optional in the harness and out of the core crate.

---
name: linux-isolation-interoperability
description: "Use when PTYs must work inside or across namespace-based sandboxes, containers or VMs: Bubblewrap, nono, OCI runtimes, Podman, LXC/LXD/Incus, gVisor, systemd confinement, KVM/QEMU and Firecracker guests. Not for one Linux enforcement mechanism on its own (linux-security-enforcement)."
---

# Linux isolation interoperability

## Scope

Reason about composed security boundaries and console transport, not administer every isolation platform. Use linux-security-enforcement for individual mechanisms and pty-conformance-testing for independent verification.

## Method

1. Identify the concrete consumer and topology: native process, namespace/container, alternative syscall runtime or virtual machine. Map host/guest kernel, device instances, descriptor holders, controlling terminal, process lifecycle and transport.
2. Determine the actual policy, runtime/kernel versions and expected terminal operations. Check whether a master is transferred through a local console socket, forwarded as bytes or attached through a virtual device. Do not confuse same-kernel FD delegation with cross-VM transport.
3. Read runtime documentation and relevant issue/fix history. Prefer a small native/namespace fixture before adopting container or VM infrastructure. Use only authorized disposable environments and bounded resources.
4. Keep strict-pty free of sandbox orchestration and environment-specific management unless an approved requirement demands a minimal interface. Do not change caller security policy or emulate an unsupported operation silently.
5. For pty-conformance, define a profile with prerequisites, expected allowed/denied operations, independent oracle and teardown. Record the configuration, distinguish unsupported from failure, and compare equivalent claims only. Escalate to perspective review before expanding the environment matrix.

## Verification

Check devpts and peer identity, descriptor transfer, permissions, expected failure, byte semantics and cleanup where relevant. Report the actual tested environment, not general product compatibility.

## Environment notes

Read only the notes relevant to the task.

### Bubblewrap
Bubblewrap composes Linux namespaces and other primitives according to caller arguments; it is not a universal policy. Review user/mount/PID/session configuration, devpts exposure, inherited descriptors and controlling-terminal authority. Use isolated unprivileged test fixtures where supported; compare configured policy to actual behavior.
Source: https://github.com/containers/bubblewrap

### nono
Inspect the actual version's backend, supported OS mechanisms, inherited resources, policy and CLI/API contracts. Treat it as a test environment, not a strict-pty dependency. Verify restrictions through independent fixtures and check allowed versus denied PTY operations. Do not assume backend guarantees transfer across platforms.
Source: https://github.com/nolabs-ai/nono (formerly always-further/nono)

### OCI runtimes
Distinguish runtime spec, manager and low-level runtime. Examine terminal setup, devpts mounts, console sockets, SCM_RIGHTS, process/session and lifecycle ownership. The master may be received by a host process while the slave is used in another namespace. Keep authentication, process supervision and policy outside strict-pty.
Sources: https://github.com/opencontainers/runtime-spec ; https://github.com/opencontainers/runc/blob/main/docs/terminals.md ; https://github.com/youki-dev/youki

### Podman and rootless containers
Record rootless/rootful execution, user mappings, actual OCI runtime, mount/devpts and applied LSM/seccomp policy. Test ordinary interactive I/O and console interoperability only where needed. Avoid privileged containers or host device passthrough merely to obtain passing results.
Source: https://docs.podman.io/

### LXC, LXD and Incus
Distinguish system containers from VMs and unprivileged from privileged configurations. Review devpts, device policy, user mappings, console API and namespace boundaries. Test an authorized disposable environment rather than implementing a container manager; record actual platform and policies.
Sources: https://linuxcontainers.org/lxc/ ; https://documentation.ubuntu.com/lxd/ ; https://linuxcontainers.org/incus/

### gVisor
A userspace kernel/runtime may expose different syscall coverage and behavior from native Linux. Check documented support, runtime version and platform. Test actual PTY contracts; mark unsupported behavior rather than disguising it via an adapter.
Source: https://gvisor.dev/docs/

### Firecracker
A microVM has a guest kernel and a host-side VMM boundary. Guest descriptors cannot simply be passed as host SCM_RIGHTS descriptors across that boundary. Distinguish guest PTYs, virtual console/transport and VMM API; review host jailer, seccomp and resource assumptions. Use a preconfigured disposable guest only if a concrete consumer requires it; no VMM backend in strict-pty.
Source: https://github.com/firecracker-microvm/firecracker/tree/main/docs

### KVM and QEMU
Distinguish guest OS, virtual device/console transport, host process and KVM interface. Host PTY-backed virtual consoles are separate objects from guest PTYs. Test the relevant side and record guest/host kernels and configuration. Do not conflate virtualized console behavior with Linux PTY conformance.
Sources: https://docs.kernel.org/virt/kvm/ ; https://www.qemu.org/docs/master/

### Native and service confinement
Understand unshare/setns and systemd service sandboxing in terms of actual namespace, capability, device and syscall policy. Inspect effective service configuration, not a directive name alone. Use isolated test units/helpers only on authorized infrastructure. The core library must not modify service or host security configuration.
Sources: https://man7.org/linux/man-pages/man2/unshare.2.html ; https://man7.org/linux/man-pages/man2/setns.2.html ; https://www.freedesktop.org/software/systemd/man/<version>/systemd.exec.html

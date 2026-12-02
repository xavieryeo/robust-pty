# Linux security historical lessons

These entries supplement the existing starting corpus. They are not a vulnerability audit. Check the current applicable source, versions and policy before use. Proposed tests have not been implemented or executed.

## SEC-001 — Capability sets and namespaces
Classification: documented semantics. UID 0 is not necessarily host root; effective capabilities are not the only capability set that matters. Check all relevant sets, namespace ownership and exec transitions. Test with an isolated unprivileged helper and record credentials. Source: https://man7.org/linux/man-pages/man7/capabilities.7.html ; https://man7.org/linux/man-pages/man7/user_namespaces.7.html

## SEC-002 — no_new_privs is not privilege removal
Classification: documented semantics. It constrains privilege gains through exec, not existing authority. Verify the actual credential and FD state separately. Source: https://docs.kernel.org/userspace-api/no_new_privs.html

## SEC-003 — Existing descriptor authority
Classification: documented mechanism-dependent behavior. Restricting future acquisitions need not revoke existing open handles. Check Landlock ABI and operation-specific rules, including device ioctl acquisition semantics; do not generalize to all LSMs. Verify newly opened versus existing descriptors in isolated fixtures. Source: https://docs.kernel.org/userspace-api/landlock.html ; https://man7.org/linux/man-pages/man7/unix.7.html

## SEC-004 — Terminal input injection in sandboxed applications
Classification: historical vulnerability, CVE-2017-5226 in bubblewrap, which Flatpak uses. A sandboxed process in the caller's session could inject input into the parent terminal with TIOCSTI. bubblewrap 0.1.6 (2017-01-10) fixed it by always calling setsid(); 0.1.7 (2017-01-18) made that opt-in as --new-session because it broke shell job control, and recommends neutralizing TIOCSTI another way, such as the seccomp filter Flatpak uses, when --new-session is not used. Since 0.1.7 the protection therefore depends on how the caller invokes bubblewrap. Both release notes write the ID as CVE-2017-522. Recheck the conditions for the version in use. Terminal authority and controlling-terminal exposure matter even when other resources are restricted. Review Bubblewrap caller-policy requirements; do not reproduce against a real parent terminal. Proposed regression: isolated synthetic session with the intended terminal-authority policy and an independently checked denial. Sources: https://www.cve.org/CVERecord?id=CVE-2017-5226 ; https://github.com/containers/bubblewrap/releases/tag/v0.1.6 ; https://github.com/containers/bubblewrap/releases/tag/v0.1.7

## SEC-005 — Syscall filtering is not a complete sandbox
Classification: documented design limitation. Seccomp reduces exposed syscall surface; other mechanisms govern identity, object authority and isolation. Test denied required operations and no silent fallback. Source: https://docs.kernel.org/userspace-api/seccomp_filter.html

## SEC-006 — Tracing is not neutral
Classification: documented tracing semantics and measurement limitation. ptrace can change stops, signal handling, scheduling and privilege transitions; audit and trace buffers may lose events. Keep observations scoped, record restrictions, and confirm results without tracing. Sources: https://man7.org/linux/man-pages/man2/ptrace.2.html ; https://docs.kernel.org/trace/ ; https://docs.kernel.org/admin-guide/LSM/Yama.html

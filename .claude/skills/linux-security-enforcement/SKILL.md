---
name: linux-security-enforcement
description: "Use when code runs under, or tests depend on, Linux enforcement: credentials, capabilities, DAC/ACLs, SELinux, AppArmor, Landlock, seccomp, user-namespace privilege, device access, privilege transitions and descriptor delegation under those controls. Not for the threat model (systems-security-engineering)."
---

# Linux security enforcement

## Scope

Understand the actual authority and enforcement mechanisms under which PTY operations run. Apply systems-security-engineering for the threat model; use this skill for Linux-specific semantics.

## Method

1. Identify actor, resource, namespace, kernel/ABI, credential sets, existing descriptors and requested guarantee. Establish which controls are active and who configured them.
2. Determine whether each control mediates acquisition, subsequent use, transfer, execution or a particular ioctl. Check inheritance, privilege transitions, scope, enforcement state, exceptions and interactions. Do not infer a guarantee from a product name.
3. Read relevant versioned primary documentation and historical security findings. Identify the exact failed operation and distinguish confirmed denial from unsupported behavior; errno alone may not explain the cause.
4. Keep strict-pty a library: do not silently install filters, modify LSM profiles, drop credentials, change namespace membership, relax policy or claim to sandbox a caller. Expose explicit failure for unmet strict guarantees; preserve meaningful errors.
5. In pty-conformance, create isolated, bounded security profiles only where useful. Establish expected allowed and denied behavior independently; verify enforcement is actually active. Report unsupported/skip/harness failure distinctly. Do not silently privilege tests or disable host protections.

## Verification

Record kernel/config, user/mount namespace, credentials/capability sets, active policy/filter and relevant device access. Test authority-bearing operations, FD inheritance/transfer and cleanup; distinguish policy denial from implementation defect. Link historical findings and residual assumptions. Consult [security history](../historical-failure-analysis/knowledge/linux-security.md).

## Mechanism notes

Read only the notes relevant to the task.

### Credentials and DAC
Distinguish real, effective, saved and filesystem IDs, supplementary groups, mode bits and ACLs. Evaluate authority in the relevant user namespace and the actual caller context. Check permissions at acquisition versus subsequent operations; do not infer revocation from a change in pathname permissions. Test unprivileged helper processes without changing host identities.
Sources: https://man7.org/linux/man-pages/man7/credentials.7.html ; https://man7.org/linux/man-pages/man5/acl.5.html

### Linux capabilities
Inspect permitted, effective, inheritable, bounding and ambient sets and file capabilities; relate checks to the governing user namespace. Dropping the effective set is not equivalent to dropping all current and future privilege. Evaluate the effect of exec, securebits and no_new_privs. In conformance, record actual sets and namespace context; test without unnecessary capabilities.
Source: https://man7.org/linux/man-pages/man7/capabilities.7.html

### SELinux
Understand subjects/domains, object types, policy decisions, transitions and enforcement state. An allowed open does not imply every ioctl or descriptor use is allowed. Investigate actual policy and AVC records; do not switch to permissive mode or generate blanket allow rules just to pass a test. Test authorized profiles in dedicated environments and distinguish expected denial from library failure.
Sources: https://github.com/SELinuxProject/selinux ; https://docs.kernel.org/admin-guide/LSM/SELinux.html

### AppArmor
Understand profiles, pathname mediation, profile transitions and operation-specific policy. Verify the installed and enforced profile, namespace context and kernel/userspace versions. Use denial logs and actual policy; do not assume DAC or an open descriptor determines all AppArmor outcomes. Do not modify host policy to make tests pass.
Sources: https://docs.kernel.org/admin-guide/LSM/apparmor.html ; https://gitlab.com/apparmor/apparmor

### Landlock
Check supported ABI, handled access rights, rule composition, inheritance and restrictions on existing handles. Landlock device ioctl restrictions introduced in ABI 5 have acquisition-time semantics; consult the target ABI for already-open descriptors and transferred handles. Landlock is not a general revocation mechanism. In fixtures apply restrictions only to an isolated child; verify pre-opened versus newly opened devices and record unsupported ABI separately.
Source: https://docs.kernel.org/userspace-api/landlock.html

### Seccomp
Understand syscall and argument filtering, architecture/ABI, return actions, inheritance and no_new_privs. Seccomp reduces syscall exposure; it does not constitute complete isolation or general pointer-aware pathname mediation. A denied or unavailable PTY operation may share errno with other failures. Test explicit denial of a required operation in a helper and ensure strict mode does not silently fall back. Never weaken the host filter to run tests.
Sources: https://docs.kernel.org/userspace-api/seccomp_filter.html ; https://man7.org/linux/man-pages/man2/seccomp.2.html

### Namespaces and devpts
Distinguish user namespace privilege scope, UID/GID mapping, mount namespace visibility and devpts instances. Descriptor references may survive namespace changes and cross boundaries. Test correct peer resolution or explicit refusal without changing global mounts or requiring privilege escalation on shared CI. Record namespace and mount configuration.
Sources: https://man7.org/linux/man-pages/man7/user_namespaces.7.html ; https://man7.org/linux/man-pages/man7/mount_namespaces.7.html ; https://docs.kernel.org/filesystems/devpts.html

### Device and resource controls
Distinguish character-device acquisition, DAC/LSM checks, ioctl-specific checks, cgroup device controls and rlimits. Existing FDs may retain authority subject to mechanism-specific checks. Test a newly opened and already-held resource separately where relevant. Use isolated helpers with reduced RLIMIT_NOFILE; do not exhaust global PTY slots. Cgroups manage resources and may implement additional controls; they do not alone provide isolation.
Sources: https://docs.kernel.org/admin-guide/cgroup-v2.html ; https://man7.org/linux/man-pages/man2/getrlimit.2.html ; https://man7.org/linux/man-pages/man2/ioctl.2.html

### Privilege transitions and delegation
no_new_privs restricts privilege gains via exec; it does not drop existing authority. Evaluate setuid, file capabilities, securebits and execution transitions together. SCM_RIGHTS transfers a reference to an open file description, not proof of authorization, origin or exclusivity. Authenticate the IPC peer at an application boundary and validate received descriptors separately. Avoid process-wide changes in strict-pty.
Sources: https://docs.kernel.org/userspace-api/no_new_privs.html ; https://man7.org/linux/man-pages/man7/unix.7.html ; https://man7.org/linux/man-pages/man7/capabilities.7.html

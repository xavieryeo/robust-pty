# Linux historical pitfalls

## LINUX-001 — Retrying close can close a reused descriptor

Documented Linux-specific pitfall. Linux releases the FD number early during close; a later error need not mean it is still open. Another thread may obtain the same number. Never blindly retry close on Linux; prefer RAII and distinguish release from delayed I/O error reporting. Review all release paths; use safely modeled fault injection and isolated allocation/teardown tests. Other Unix platforms differ.

Source: https://man7.org/linux/man-pages/man2/close.2.html

## LINUX-002 — Nonatomic CLOEXEC leaves an inheritance race

Documented concurrency pitfall in multithreaded programs with concurrent fork/exec. A separate fcntl after acquisition creates a window for unintended inheritance. Request atomic flags when required. CLOEXEC prevents exec inheritance, not fork inheritance. Inspect flags and use isolated exec fixtures; stress tests alone cannot establish atomicity.

Sources: https://man7.org/linux/man-pages/man2/open.2.html ; https://man7.org/linux/man-pages/man2/dup.2.html ; https://man7.org/linux/man-pages/man2/recvmsg.2.html

## LINUX-003 — FD ownership is not exclusive open-file-description ownership

Documented dup/SCM_RIGHTS semantics. Different FD numbers can reference one open file description; status flags such as O_NONBLOCK are shared while FD_CLOEXEC is per descriptor. Do not claim transfer proves all sender aliases were released. Verify shared status flags and independent descriptor flags with duplicate/transfer fixtures.

Sources: https://man7.org/linux/man-pages/man2/open.2.html ; https://man7.org/linux/man-pages/man2/dup.2.html ; https://man7.org/linux/man-pages/man7/unix.7.html

## LINUX-004 — Pathname peer opening can resolve the wrong devpts instance

Documented Linux TIOCGPTPEER rationale (Linux 4.13 onward; availability may depend on policy). Path resolution across mount namespaces may not identify the correct slave. Prefer descriptor-based opening and reject prohibited fallback in strict mode. Test isolated namespaces where authorized, record unsupported conditions, and verify cleanup on unavailable/denied operation. Do not change global mounts.

Source: https://man7.org/linux/man-pages/man2/TIOCGPTPEER.2const.html

## LINUX-005 — Ancillary descriptors may be truncated or unexpected

Documented Unix SCM_RIGHTS semantics. Receiving descriptors accepts capabilities. Validate framing, count and MSG_CTRUNC; release every received owned FD on rejection, request MSG_CMSG_CLOEXEC. Endpoint validation is not peer authorization. Test missing, extra, truncated ancillary data and wrong endpoint in isolated socketpair fixtures; measure FD deltas.

Sources: https://man7.org/linux/man-pages/man2/recvmsg.2.html ; https://man7.org/linux/man-pages/man7/unix.7.html

## LINUX-006 — Closing a descriptor does not wake a call blocked on it

Documented Linux behavior (close(2), man-pages 6.20). A blocking read or write holds a reference to the open file description, which stays open until the call completes, so after another thread closes the descriptor the blocked call can still complete successfully. The freed number can meanwhile be reused, which adds further races. Teardown must first make the blocked call return through an explicit wakeup, then release the descriptor. Proposed verification: isolated fixture with a bounded deadline: block a read on a fresh master, close its descriptor from another thread, confirm the read is still blocked, then wake it. Not yet implemented or run.

Source: https://man7.org/linux/man-pages/man2/close.2.html (section "Multithreaded processes and close()")

## LINUX-007 — Identifying an adopted PTY descriptor

Documented interfaces plus implementation-specific behavior read from Linux 7.3.7 source (2026-11-30) and man-pages 6.20; not yet observed in a fixture. A received descriptor number says nothing about what it refers to, and adopting the wrong object as a typed master or slave breaks every later guarantee.

- Device type (documented): fstat gives S_ISCHR and st_rdev. /dev/ptmx is character device 5:2 (pts(4), devices.txt), and a master descriptor keeps that inode whether it was opened through /dev/ptmx or /dev/pts/ptmx. Unix98 slaves are majors 136–143 (devices.txt); 7.3.7 creates every slave inode as MKDEV(136, index) (fs/devpts/inode.c). Legacy BSD PTYs (majors 2 and 3) and other terminals such as /dev/tty (5:0) are not Unix98 PTYs.
- Master role (partly documented): TIOCPKT works only on a master and returns ENOTTY otherwise (TIOCPKT(2const)); ptsname(3) fails with ENOTTY when fd is not a master. The read-only TIOCGPKT and TIOCGPTLCK (Linux 3.8) are handled only by the master's ioctl table in 7.3.7 (pty_unix98_ioctl in ptm_unix98_ops), so on a slave with the default N_TTY line discipline they end in ENOTTY (n_tty_ioctl, tty_mode_ioctl, tty_ioctl). TIOCGPTN, which C libraries use for ptsname, is not documented in man-pages 6.20.
- Pairing (implementation-specific): each devpts instance numbers its PTYs independently (devpts.rst), so equal indices, ptsname results or TIOCGDEV values do not prove that a master and slave belong together. TIOCGDEV is undocumented; on a master it reports the linked slave's device number (tty_pair_get_tty). TIOCGPTPEER opens the slave's own devpts dentry (ptm_open_peer_file), so equal (st_dev, st_ino) between that descriptor and a received slave identifies the pair. TIOCGPTPEER creates a new slave reference: pass O_NOCTTY and O_CLOEXEC and close it after comparing. On a non-master terminal it returns EIO in 7.3.7 (ptm_open_peer), which TIOCPKT(2const) does not list.
- Access and flags (documented): fcntl(F_GETFL) & O_ACCMODE gives the access mode. Status flags such as O_NONBLOCK belong to the open file description and are shared by every duplicate (F_GETFL(2const)); FD_CLOEXEC belongs to the descriptor (F_GETFD(2const)).
- Diagnostics (implementation-specific): /proc/PID/fdinfo for a master includes a tty-index line (pty_show_fdinfo), not documented in man-pages 6.20.

Prevention: run read-only checks before typing an adopted descriptor, close it on rejection, gate on the documented checks and treat the undocumented ones as supporting evidence. No check establishes provenance or exclusive ownership: other processes may hold duplicates of the master or the slave. Proposed verification: isolated fixtures with a fresh master, its slave, the slave of a different PTY, a pipe, a regular file and a socket, never the developer's terminal; record each check's result and errno, and repeat across two devpts instances where authorized. Not yet implemented or run.

Sources: man-pages 6.20: pts(4), ptsname(3), TIOCPKT(2const), F_GETFL(2const), F_GETFD(2const) (https://man7.org/linux/man-pages/). Linux 7.3.7 (https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/tree/?h=v7.3.7): drivers/tty/pty.c (pty_unix98_ioctl, ptm_open_peer, ptm_open_peer_file, pty_show_fdinfo), drivers/tty/tty_io.c (tty_ioctl, tty_pair_get_tty, TIOCGDEV), drivers/tty/n_tty.c, drivers/tty/tty_ioctl.c, fs/devpts/inode.c, include/uapi/linux/major.h, Documentation/admin-guide/devices.txt, Documentation/filesystems/devpts.rst.

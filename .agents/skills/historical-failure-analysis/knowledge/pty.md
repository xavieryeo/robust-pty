# PTY pitfalls and open investigations

## PTY-001 — Peer hangup is not necessarily permanent local closure

Lifecycle pitfall plus Linux behavior to verify; exact EIO/EOF/readiness/reopen conditions depend on state and kernel. Buffered output may remain after slave closure; a slave may reopen while a master remains open. Do not blindly map every EIO to permanent EOF or spin on repeated HUP. Define drain/close/reopen policy. Test raw-mode fixture, close last slave reference, drain, record results, reopen where permitted; use deadlines and idle CPU checks. Treat observations as scoped unless an ABI guarantee is established.

Sources: https://man7.org/linux/man-pages/man7/pty.7.html ; https://man7.org/linux/man-pages/man2/read.2.html ; https://man7.org/linux/man-pages/man2/poll.2.html

## PTY-002 — Terminal data can be transformed or consumed

Documented termios/line discipline semantics. Canonical editing, echo, newline conversion, signal characters, flow control and flush can change input/output. PTYs are not transparent bidirectional pipes. Configure and verify raw mode for byte-exact tests; test canonical behavior separately. Use synthetic bytes and explicit settings.

Source: https://man7.org/linux/man-pages/man3/termios.3.html

## PTY-003 — Controlling terminal and input authority

Documented Linux terminal semantics. Terminal operations may affect session/group state or inject input under certain permissions and kernel settings. Use O_NOCTTY where acquisition is unintended; avoid unnecessary TIOCSTI exposure. Test isolated helper sessions and controlling-terminal state, not the developer's real terminal.

Sources: https://man7.org/linux/man-pages/man2/open.2.html ; https://man7.org/linux/man-pages/man2/TIOCSCTTY.2const.html ; https://man7.org/linux/man-pages/man2/TIOCSTI.2const.html

## PTY-004 — Concurrent handover hangs and output loss

Unverified upstream issue report; pty-process #24. A reported D-Bus client/daemon scenario had intermittent hangs and missing output under many concurrent requests. The issue is open (opened 2026-04-16). The reporter can reproduce it only when the descriptors are sent over D-Bus, and writes that it "does not reproduce if the daemon uses the blocking API of pty-process", which points at the async path; they are unsure whether zbus or pty-process is at fault. Affected versions, resolution and root cause must be rechecked. Investigate aliasing, reactor registration/deregistration, terminal mode and lifecycle via bounded reproducer; do not assume pty-process is responsible or strict-pty fixes it. Proposed: socketpair handover fixtures and a faithful transport integration reproduction if feasible.

Source: https://github.com/doy/pty-process/issues/24

## PTY-005 — Process exit is not stream completion

Lifecycle design pitfall. Parent or other processes may retain slave FDs after a child exits; buffered bytes may remain, or endpoint closure may precede process exit. Track process events separately; a PTY library cannot establish process-tree containment. Test retained slave reference, controlled final write, explicit closure and bounded cleanup.

Sources: https://man7.org/linux/man-pages/man7/pty.7.html ; https://man7.org/linux/man-pages/man2/close.2.html

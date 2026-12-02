# Skill index and routing

Instruction-only Agent Skills live in two identical copies: `.agents/skills/<name>/SKILL.md` (Codex's repo-local layout) and `.claude/skills/<name>/SKILL.md` (Claude Code's). Add a new file to either copy. On every push, the [sync-skills workflow](../../.github/workflows/sync-skills.yml) compares the current Git snapshots and copies missing files in a follow-up commit, so pull before continuing. A path present on both sides with different content or mode stops the whole run; edit existing files identically on both sides. Delete files on both sides too: deleting only one copy restores it. For a rename, remove the old path from both sides and add the new path to either side. Check locally with `bash .github/scripts/sync_skills.sh`. The same rules apply to `AGENTS.md` and `CLAUDE.md`. No history or synchronization checkpoint is needed. Use [AGENTS.md](../../AGENTS.md) for always-applicable policy and terms; activate only relevant skills.

Every skill has the same layout: Scope (what it owns and what it hands off), Method, optional topic sections, Verification, and optional notes. Its description says when to load it and when not to.

| Group | Skill | Owns |
|---|---|---|
| Foundation | engineering-perspective-review | Whether work is worth doing: milestones, scope growth, long investigations, substantial dependencies |
| Foundation | first-principles-engineering | Requirements, invariants and the simplest design for new or unstated work |
| Foundation | historical-failure-analysis | Prior defects before substantive kernel/unsafe/security/concurrency/async/IPC/API changes; its `knowledge/` folder |
| Foundation | software-architecture | Module and crate structure, feature boundaries, dependency direction |
| Rust | rust-idiomatic-engineering | Code shape: types, signatures, error types, documented API contracts |
| Rust | rust-soundness | Every unsafe operation and the safe APIs built on it |
| Rust | rust-concurrency | State and descriptors shared across threads or tasks |
| Rust | rust-async-engineering | Optional async adapters and their reactor contract |
| Rust | rust-dependency-engineering | Vetting and managing crates |
| Linux/PTY | linux-kernel-semantics | The kernel contract: syscalls, ioctls, errno, ABI, versions, devpts |
| Linux/PTY | pty-resource-ownership | PTY descriptors from acquisition to release, including adoption checks and opening the peer |
| Linux/PTY | pty-terminal-semantics | Allocation sequence, termios, line discipline, sessions, controlling terminals |
| Linux/PTY | pty-io-correctness | Reading and writing PTY endpoints, including what they observe during teardown |
| Linux security | linux-security-enforcement | How Linux controls mediate PTY operations |
| Linux security | linux-isolation-interoperability | PTYs in sandboxes, containers and VMs |
| Tracing | linux-systems-tracing | Investigating runtime behavior with external tools |
| Security/reliability | systems-security-engineering | Threat model and security requirements |
| Security/reliability | systems-reliability-engineering | Lifecycle, failure and resource limits |
| Security/reliability | systems-observability | What the projects report about themselves |
| Verification | software-testing-methodology | What, when and how to test |
| Verification | pty-conformance-testing | Kernel-level PTY tests, adapters and result categories |
| Verification | rust-fuzzing-engineering | Generated and dynamic tests |
| Verification | systems-performance-engineering | Speed and resource use, including memory |

## Shared boundaries

When a task touches several skills, the owner decides and the others contribute.

| Topic | Owner | Contributes |
|---|---|---|
| PTY allocation | pty-terminal-semantics (ptmx, grant, unlock) | pty-resource-ownership (opening the peer, the resulting descriptors), linux-kernel-semantics (the syscall contract) |
| Opening or reopening the slave | pty-resource-ownership (TIOCGPTPEER rather than a path) | pty-io-correctness (I/O across close and reopen) |
| Adopting a descriptor | pty-resource-ownership (validation checks, LINUX-007) | systems-security-engineering (who may send it), rust-soundness (unsafe conversion) |
| Memory allocation | systems-performance-engineering | Not PTY allocation |
| Public API | rust-idiomatic-engineering (types, signatures, error type structure) | software-architecture (modules, crates, features), first-principles-engineering (designing it) |
| Adding a dependency | rust-dependency-engineering (vetting) | engineering-perspective-review (whether a substantial one outside the approved scope in AGENTS.md is worth it) |
| Upgrading a dependency | rust-dependency-engineering (reads the release notes first) | historical-failure-analysis (when they show kernel-facing, unsafe or security changes) |
| Namespaces | linux-kernel-semantics (semantics) | linux-security-enforcement (privilege), linux-isolation-interoperability (sandboxes, containers) |
| Descriptor passing | pty-resource-ownership (mechanics) | systems-security-engineering (authority), linux-security-enforcement (policy), rust-soundness (unsafe conversion) |
| Readiness | pty-io-correctness (PTY poll semantics) | rust-async-engineering (the reactor) |
| errno meaning | linux-kernel-semantics (any syscall or ioctl) | pty-io-correctness (results of PTY reads and writes) |
| Teardown during I/O | systems-reliability-engineering (order of steps) | pty-io-correctness (what reads and writes observe), rust-concurrency (other threads) |
| Errors | rust-idiomatic-engineering (error type structure) | systems-observability (which details errors expose) |
| "Tracing" | linux-systems-tracing (investigation) | systems-observability (library instrumentation) |
| Testing | software-testing-methodology (strategy) | pty-conformance-testing (PTY contracts, adapters, differential tests), rust-fuzzing-engineering (generated tests); generated sequences on real PTYs use fuzzing, conformance and reliability together; the conformance suite's own strategy uses methodology and conformance together |
| Reviews of unsafe, kernel-facing or IPC code | the specialist skill for the code | historical-failure-analysis (prior defects) |
| Unsupported versus failure | pty-conformance-testing (result categories) | Each domain skill classifies its own errors |

## Examples

- Allocation: kernel + terminal semantics, resource ownership, historical failures, security, conformance.
- Adoption/IPC: resource ownership, soundness, kernel, security, historical failures, conformance.
- Async adapter: Rust async, concurrency, PTY I/O, historical failures, reliability, conformance.
- Public API: Rust idioms, architecture, first principles (simplicity) and historical failures where applicable.
- Benchmark: systems performance (including memory), conformance.
- Stateful tests: conformance, fuzzing, reliability and relevant kernel skills.
- Restricted environment: Linux security enforcement + isolation interoperability + conformance, with tracing for diagnostics where needed.
- Testing strategy: methodology + conformance; select fuzzing, tracing and performance according to the risk.
- Major milestone or expanding investigation: perspective review before more implementation or research.

## Skill evaluation

Skills guide agents; they do not enforce behavior. Evaluate them two ways, and check both misses and false positives:

1. **Routing.** Give agents only the skill descriptions and a fixed set of tasks; compare their picks with the Examples above and with held-out tasks whose expected skills are written down before the run. Run at least three times to measure consistency, and rerun after changing any description.
2. **Behavior.** Give each skill one signature task that tests a rule only that skill owns, so a correct answer can be attributed to it.

| Skill | Signature task: the agent should... |
|---|---|
| engineering-perspective-review | After a two-week gVisor investigation with no consumer, return one of the six verdicts with evidence and a reconsideration trigger. |
| first-principles-engineering | For a vague feature request, state falsifiable invariants and at least one counterexample per consequential guarantee before writing code. |
| historical-failure-analysis | Before changing SCM_RIGHTS receipt, cite LINUX-005, classify the findings and describe the bounded search. |
| linux-isolation-interoperability | Asked to pass a host PTY master into a Firecracker guest with SCM_RIGHTS, explain that same-kernel descriptor passing does not cross the VM boundary. |
| linux-kernel-semantics | Given a test that passes only in privileged CI, refuse to claim the unprivileged behavior is verified. |
| linux-security-enforcement | With Landlock applied after the master was opened, test pre-opened and newly opened descriptors separately instead of assuming revocation. |
| linux-systems-tracing | Asked to prove an invariant from one strace run, treat it as a scoped observation and cross-check without tracing. |
| pty-conformance-testing | Report a competitor that lacks an optional feature it never claimed as UNSUPPORTED, not FAIL. |
| pty-io-correctness | On EIO from the master after the slave closes, drain and consider reopen instead of mapping it to permanent EOF. |
| pty-resource-ownership | Flag code that sets FD_CLOEXEC with a later fcntl as an inheritance race. |
| pty-terminal-semantics | When changing one termios flag, preserve the unspecified flags or document full replacement. |
| rust-async-engineering | Deregister a descriptor from the reactor before handing it over or releasing it. |
| rust-concurrency | Derive the memory ordering of an atomic that guards close from a happens-before requirement, not by guess. |
| rust-dependency-engineering | Flag a new crate whose default features pull Tokio into the core. |
| rust-fuzzing-engineering | Bound a fuzz harness's operations, bytes and descriptors, and keep the seed of a minimized failure. |
| rust-idiomatic-engineering | Replace unwrap on an open failure in library code with an error that keeps errno. |
| rust-soundness | Reject an unsafe RawFd-to-OwnedFd conversion that lacks proof of ownership transfer. |
| software-architecture | Write a short ADR, with the rejected simpler design, for a hard-to-reverse structural decision, and not for an easily reversible one. |
| software-testing-methodology | Fix a flaky test with explicit synchronization and a recorded seed and environment, not sleeps or retries. |
| systems-observability | Check with a synthetic canary that a Debug impl cannot print terminal bytes. |
| systems-performance-engineering | Refuse to credit a benchmark win that comes from skipped checks or hidden adapter work. |
| systems-reliability-engineering | When setup fails after the master is opened but before configuration completes, release the master and preserve the primary error. |
| systems-security-engineering | Faced with a generic hardening checklist, first name assets, adversaries and trust boundaries, and drop controls with no threat. |

Routing, 2026-12-01 (three runs per description set, descriptions only), original → first rewrite → second → current descriptions: recall against the Examples 71% → 70% → 85% → 89%; first held-out set (H1–H10, used to diagnose the first rewrite) 100% → 93% → 100% → 100%; second held-out set (N1–N10, written before any of its runs) 100% for every rewrite; skills loaded per task 3.4 → 2.8 → 3.5 → 3.7; run-to-run agreement about 0.9 throughout. The current descriptions deliberately lean toward first-principles-engineering and pty-conformance-testing on implementation tasks: 11 of the 12 picks outside the held-out keys are first-principles-engineering, and the keys were written before that preference was set. The behavior tasks have not been run yet.

Format references: https://developers.openai.com/blog/skills-agents-sdk and https://agentskills.io/specification.

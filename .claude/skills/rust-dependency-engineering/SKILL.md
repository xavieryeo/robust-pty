---
name: rust-dependency-engineering
description: "Use when adding, upgrading, removing or auditing a crate: Cargo features, MSRV, lockfiles, advisories and supply chain, build scripts and release compatibility. Read the release notes before upgrading, and load historical-failure-analysis too if they show kernel-facing, unsafe or security changes. Whether a substantial dependency outside the approved scope in AGENTS.md is worth having at all: engineering-perspective-review."
---

# Rust dependency engineering

## Scope

Owns vetting and managing crates: features, versions, MSRV, lockfiles, advisories, release notes and build scripts. Release notes that show kernel-facing, unsafe or security changes also bring in historical-failure-analysis. Whether a substantial dependency outside the approved scope in AGENTS.md is worth it at all is engineering-perspective-review.

## Method

- Identify the capability; compare std/rustix features and candidates. Evaluate direct/transitive dependencies, features, licenses, unsafe/FFI, build scripts, provenance, maintenance and advisory history. Avoid unneeded defaults.
- Keep Tokio and optional adapters out of the core dependency graph when disabled. Check minimal and supported feature combinations.
- Derive versions/MSRV from manifests and actual tests. Document reproducibility policy: committed lockfile for workspace/CI if chosen; published library consumers resolve their own dependencies.
- Treat build scripts and native dependencies as executable trusted code. Do not execute unknown reproducer scripts. Inspect actual advisory applicability and fixed versions rather than blindly upgrading.
- Keep updates narrow; inspect lockfile changes and feature graph, avoid suppressing warnings. Advisory checks do not establish security.

## Verification

Use cargo metadata/tree and relevant feature/MSRV/target builds once available. Run RustSec/cargo audit or equivalent where available; consider cargo deny for specific policy needs. Report new transitive dependencies, rationale, tools unavailable and unrun checks.

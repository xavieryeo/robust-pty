# robust-pty

Engineering doctrine for proposed Linux-first PTY infrastructure and independent PTY conformance work. See [AGENTS.md](AGENTS.md) for scope and guarantees; implementation is not present yet.

## Install the engineering skills

Shared skills and their reference knowledge live in [xavieryeo/robust-skills](https://github.com/xavieryeo/robust-skills). This repository consumes a pinned release through [APM](https://github.com/microsoft/apm).

After cloning, install APM in a Python environment (Python 3.11 or later), then install the locked skills:

```sh
python -m pip install apm-cli==0.39.3
apm install --frozen
```

APM populates `.agents/skills/` for Codex and `.claude/skills/` for Claude Code. The [routing index](.agents/skills/engineering-skill-routing/SKILL.md) selects the relevant specialist skills. Keep `apm_modules/` as well: APM rewrites cross-skill links to reference the installed package there. These generated directories are ignored by Git.

`AGENTS.md` and `CLAUDE.md` remain project-owned, identical files. Edit both when changing project doctrine; CI checks their equality.

## Change shared skills

Edit and release skills in **robust-skills**. Then update the dependency's `ref` in `apm.yml` here and run:

```sh
apm install
apm audit --ci
```

Review the changes and commit `apm.yml` and `apm.lock.yaml` together. The manifest selects a release; the lockfile records its resolved commit and file hashes. CI uses `apm install --frozen` and audits the installation. Direct edits to installed skills are temporary and are not published back to robust-skills.

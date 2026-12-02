# robust-pty

Engineering doctrine for proposed Linux-first PTY infrastructure and independent PTY conformance work. See [AGENTS.md](AGENTS.md) for scope and guarantees; implementation is not present yet.

## Install the engineering skills

Shared skills and their reference knowledge live in [xavieryeo/robust-skills](https://github.com/xavieryeo/robust-skills). This repository consumes a pinned release through [APM](https://github.com/microsoft/apm).

After cloning, install APM in a Python environment (Python 3.11 or later), then install the locked skills and generate project instructions:

```sh
python -m pip install apm-cli==0.39.3
apm install --frozen
apm compile
```

APM populates `.agents/skills/` for Codex and `.claude/skills/` for Claude Code. The [routing index](.agents/skills/engineering-skill-routing/SKILL.md) selects the relevant specialist skills. Keep `apm_modules/` as well: APM rewrites cross-skill links to reference the installed package there. These generated directories are ignored by Git.

## Change project policy

Edit [`.apm/instructions/project.instructions.md`](.apm/instructions/project.instructions.md), the source of this project's always-on policy, then run:

```sh
apm compile
apm install
apm audit --ci
```

APM generates `AGENTS.md` for Codex and a small `CLAUDE.md` that imports it for Claude Code. Compile the edited local policy before installing so APM recognizes that Claude already receives it through `AGENTS.md`. Commit the source, generated files and updated `apm.lock.yaml` together. Do not edit either generated file directly. Both outputs are committed so project policy is available immediately after cloning; the shared skills still need installation.

If either root file is deleted, run `apm compile` to recreate it after installing dependencies. CI installs with `--frozen`, removes and regenerates both root files, audits the result and checks for changes against the committed versions.

## Change shared skills

Edit and release skills in **robust-skills**. Then update the dependency's `ref` in `apm.yml` here and run:

```sh
apm install
apm compile
apm audit --ci
```

Review the changes and commit `apm.yml`, `apm.lock.yaml` and any changed generated instructions together. The manifest selects a release; the lockfile records its resolved commit and file hashes. Direct edits to installed skills are temporary and are not published back to robust-skills.

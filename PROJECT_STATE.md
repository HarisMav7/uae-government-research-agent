# Project state

Overwrite this file in place. It is the current truth, not a changelog.

**Last updated:** 2026-08-18

## Phase

Repository bootstrap. No research runtime exists.

## What this project is

A Python project for a research agent that will answer questions from UAE
government sources. Product behavior is described in `FLOW.md`. Technical
choices are constrained by `DECISIONS.md`.

## What exists

- Root memory files: `DECISIONS.md`, `FLOW.md`, `PROJECT_STATE.md`
- Minimal Python package: `src/uae_government_research_agent/`
  (`__init__.py` only; version `0.0.0`)
- `pyproject.toml` with no runtime dependencies
- Empty `tests/` directory
- `.gitignore` for Python bytecode, virtualenvs, packaging, and local env
  files

## What does not exist (intentionally)

- Application modules
- Chosen libraries, frameworks, or architecture components
- Source connectors, models, storage, APIs, or UIs
- Test modules, CI, or lint configuration
- Locked Python version beyond `requires-python >= 3.10`

## Current focus

Keep the repository a justified skeleton. Do not implement the research
agent until a decision names the first module and its requirement.

## Blockers

None for this phase. Open product questions (source list, access method,
output format) are not blockers for the current skeleton.

## Next actions

1. Define the first justified increment (likely: intake format, source
   inventory, or a single collection path) and record it in
   `DECISIONS.md` before writing code.
2. Do not add dependencies or packages while that increment is undefined.

## Session log

- 2026-08-18 — Created initial Python repository structure and memory
  files. No implementation modules.

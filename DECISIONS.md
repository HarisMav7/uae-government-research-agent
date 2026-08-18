# Decisions

Settled choices for this repository. Append new entries. If a later entry
supersedes an earlier one, mark the old entry as superseded and point to the
new one. Do not leave two conflicting decisions standing.

## How to use this file

- Record a decision only when it is actually made.
- Include the reason, what was rejected (if anything), and what remains open.
- Do not treat silence as a default technology choice.

---

## D001 — Python as the implementation language

**Status:** accepted  
**Date:** 2026-08-18

**Decision:** The project is a Python repository.

**Reason:** Explicit requirement for the initial repository.

**Rejected:** Other languages.

**Follow-up:** None until a runtime or packaging need appears.

---

## D002 — No unjustified implementation modules

**Status:** accepted  
**Date:** 2026-08-18

**Decision:** Do not add application modules (agents, clients, scrapers,
pipelines, APIs, storage, or similar) until a decision in this file
justifies the module and its responsibility.

**Reason:** Early module trees lock in an architecture before the research
workflow and constraints are known.

**Rejected:** Scaffolding empty `agent/`, `llm/`, `tools/`, `api/`, or
equivalent packages as a “placeholder architecture.”

**Follow-up:** When a module is needed, add a decision that names the
module, its responsibility, and why it exists now.

---

## D003 — No library or architecture component until required

**Status:** accepted  
**Date:** 2026-08-18

**Decision:** Do not select frameworks, LLM SDKs, HTTP clients, vector
stores, orchestrators, databases, web frameworks, or other architecture
components unless a concrete requirement forces the choice. Record that
choice here before adding the dependency.

**Reason:** Unjustified choices become defaults that later work has to
unwind. Government-source research also has source, citation, and
compliance constraints that should drive tooling, not the reverse.

**Rejected:** Picking a stack “to get started.”

**Open:** Python version beyond `requires-python >= 3.10`, packaging
extras, lint/test runners, and any third-party package.

---

## D004 — Persistent project memory files

**Status:** accepted  
**Date:** 2026-08-18

**Decision:** Keep project memory in three root files:

- `PROJECT_STATE.md` — current truth (overwrite in place)
- `DECISIONS.md` — settled decisions (append / supersede)
- `FLOW.md` — intended research and contribution flow

**Reason:** Explicit requirement. These files are the source of continuity
across sessions before any runtime exists.

**Rejected:** Encoding the same information only in chat history or in
code comments.

---

## D005 — Minimal installable package layout

**Status:** accepted  
**Date:** 2026-08-18

**Decision:** Use a `src/` layout with a single empty package
`uae_government_research_agent`, declared in `pyproject.toml` with no
runtime dependencies. `tests/` exists but contains no test modules yet.

**Reason:** This is the smallest structure that makes the repository a
Python project without implying application architecture. `src/` keeps
uninstalled source off the default import path.

**Rejected:** Application subpackages, lockfiles, and tooling configs
that would imply a chosen stack.

**Open:** Whether tests later live beside the package or under `tests/`.
`tests/` is reserved for now; that is not a commitment to a test runner.

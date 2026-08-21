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
extras, and lint tooling. Runtime libraries remain unjustified until
recorded here.

**Follow-up (2026-08-19):** HTTPX is the first justified runtime
dependency (D006, D010). That does not authorize other libraries.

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

**Follow-up (2026-08-19):** The `src/` layout still stands. The package is no longer empty: ingestion and planner modules, an HTTPX runtime dependency, and `unittest` modules under `tests/` were added under D006–D012.

---

## D006 — HTTPX for initial source fetching

**Status:** accepted  
**Date:** 2026-08-19

**Decision:** Use HTTPX to fetch the Phase 1 UAE government Visit Visa page.

**Reason:** The inspected page is reachable with a normal HTTP GET and returned complete server-rendered HTML. A simple, testable HTTP client was required. HTTPX met that need without browser automation.

**Rejected:** Playwright or other browser automation for this source, at this stage.

**Trade-off:** If a later government source requires JavaScript execution to expose content, browser automation may need to be evaluated then.

---

## D007 — Python stdlib html.parser

**Status:** accepted  
**Date:** 2026-08-19

**Decision:** Parse and clean fetched HTML with Python’s standard-library `html.parser`.

**Reason:** The current source is straightforward server-rendered HTML. That does not yet justify a third-party HTML parser dependency.

**Trade-off:** More complex HTML may later justify another parser.

---

## D008 — Raw source preservation

**Status:** accepted  
**Date:** 2026-08-19

**Decision:** Preserve the original fetched HTML bytes separately from cleaned document text.

**Reason:** Raw bytes allow reproducible parsing, debugging, auditing, and re-processing if the parser changes. Clean text must not be treated as the original source.

---

## D009 — Research Planner

**Status:** accepted  
**Date:** 2026-08-19

**Decision:** Add a Research Planner that turns a research question into a structured `ResearchPlan` (`objective`, `evidence_requirements`, `retrieval_strategy`) before retrieval.

**Reason:** Government questions can require several distinct pieces of evidence. Planning makes those requirements explicit instead of jumping to an answer.

**Rejected:** Using the LLM as a final-answer generator at this stage.

---

## D010 — Groq via HTTPX

**Status:** accepted  
**Date:** 2026-08-19

**Decision:** Call Groq’s HTTP chat-completions API with the existing HTTPX dependency. Do not add a Groq SDK.

**Reason:** HTTPX is already required for source ingestion. A second HTTP client library is unnecessary for the current Groq surface.

**Trade-off:** A dedicated SDK may be convenient later if the API surface becomes more complex.

**Note:** The successful live planner test used model `openai/gpt-oss-120b`, selected through `GROQ_MODEL`. The Groq API key is read from the process environment (`GROQ_API_KEY`); `.env` is not loaded by the application.

---

## D011 — Planner output validation

**Status:** accepted  
**Date:** 2026-08-19

**Decision:** Accept planner LLM output only after it parses as JSON and validates as a `ResearchPlan` (non-empty `objective`, a list of meaningful `evidence_requirements` strings, non-empty `retrieval_strategy`).

**Reason:** Downstream steps must not depend on arbitrary free-form LLM text.

---

## D012 — Planner failure behavior

**Status:** accepted  
**Date:** 2026-08-19

**Decision:** If planning fails or the LLM output is invalid, raise `PlanningError` and stop. Do not invent a fallback research plan.

**Reason:** Wrong evidence requirements would drive wrong retrieval and unsupported government claims.

**Rejected:** Silent pass-through of malformed output; guessed default plans.

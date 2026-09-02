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

---

# 2026-08-21 — Retrieval Evaluation Architecture

## D013 — Multi-strategy chunking evaluation

**Status:** accepted  
**Date:** 2026-08-21

**Decision:** Evaluate nine chunking strategies under a common retrieval
evaluation framework:

- `fixed_length`
- `sentence`
- `paragraph`
- `semantic`
- `section`
- `sliding_window`
- `hybrid`
- `structured`
- `document_specific`

All strategies use the same evaluation corpus, questions, embedding
candidates, retrieval interface, and evaluation metrics.

**Reason:** Chunking can materially affect retrieval quality. The project
will select the strategy empirically rather than assuming a conventional
chunking method is optimal.

**Rejected:** Selecting a single chunking strategy before evaluation.

**Open:** Final selection remains dependent on the complete retrieval and
evidence pipeline.

---

## D014 — Local embedding model evaluation

**Status:** accepted  
**Date:** 2026-08-21

**Decision:** Evaluate three locally executed embedding models:

- `sentence-transformers/all-MiniLM-L6-v2`
- `intfloat/e5-base-v2`
- `BAAI/bge-base-en-v1.5`

Embeddings are generated locally using Sentence Transformers without a
paid embedding API.

**Reason:** The experiment requires a reproducible and cost-efficient
comparison of embedding quality under identical retrieval conditions.

**Rejected:** Selecting an embedding model solely from published benchmark
scores or API availability.

**Open:** Final embedding selection remains dependent on the controlled
experiment and later end-to-end evaluation.

---

## D015 — FAISS as the initial vector store

**Status:** accepted  
**Date:** 2026-08-21

**Decision:** Use FAISS with an inner-product index as the initial vector
store for semantic retrieval. Embeddings are L2-normalized so inner
product corresponds to cosine similarity.

**Reason:** FAISS provides a lightweight, local retrieval backend suitable
for controlled offline experimentation without introducing infrastructure
complexity prematurely.

**Rejected:** Introducing a managed or distributed vector database before
the retrieval methodology is established.

**Open:** Alternative vector stores may be evaluated later if deployment,
scaling, filtering, or operational requirements justify it.

---

## D016 — Real UAE government retrieval evaluation dataset

**Status:** accepted  
**Date:** 2026-08-21

**Decision:** Use a real evaluation dataset consisting of 15 questions
grounded in eight official UAE government source URLs.

Each question contains an expected source URL and an evidence locator quote
used to determine whether retrieved chunks contain the required evidence.

**Reason:** Retrieval quality must be measured against real government
information rather than synthetic or fabricated documents.

**Rejected:** Using synthetic documents or fabricated government content as
the primary retrieval benchmark.

**Trade-off:** The initial dataset is intentionally small and focused on
UAE visit-visa research. It can be expanded as the research workflow
matures.

---

# 2026-08-22 — Controlled Retrieval Experiment

## D017 — 27-way chunking × embedding experiment

**Status:** accepted  
**Date:** 2026-08-22

**Decision:** Evaluate all 9 chunking strategies against all 3 embedding
models, producing 27 controlled retrieval configurations.

Every configuration uses the same evaluation corpus, 15 questions, FAISS
retrieval, and K=5 evaluation settings.

**Reason:** Holding the corpus and evaluation protocol constant isolates
the effect of chunking and embedding choices and makes their interaction
measurable.

**Metrics:**

- Hit@5
- Recall@5
- Precision@5
- MRR
- Coverage

**Result:** The strongest configuration in the current experiment is
`section + BGE`:

- Hit@5: `0.9333`
- Recall@5: `0.9333`
- Precision@5: `0.2267`
- MRR: `0.7722`
- Coverage: `0.9333`

This result is an experimental retrieval result and is not yet treated as
the final production configuration.

**Open:** Validate the retrieval configuration through the subsequent
evidence collection and evidence sufficiency stages.

---

## D018 — Offline retrieval evaluation before end-to-end RAG evaluation

**Status:** accepted  
**Date:** 2026-08-22

**Decision:** Evaluate retrieval independently before introducing final
answer generation and RAGAS-based end-to-end evaluation.

**Reason:** Separating retrieval evaluation makes it possible to identify
whether failures originate from chunking, embeddings, retrieval, evidence
selection, or final answer generation.

**Rejected:** Using RAGAS as the primary evaluation mechanism before the
retrieval layer is independently characterized.

**Follow-up:** Introduce RAGAS after Retrieval Strategy, Evidence
Collection, and Evidence Sufficiency are implemented.

---

# 2026-08-22 — Retrieval Strategy

## D019 — Deterministic Retrieval Strategy layer

**Status:** accepted  
**Date:** 2026-08-22

**Decision:** Add a Retrieval Strategy module that compiles a validated
`ResearchPlan` into structured retrieval instructions. Each evidence
requirement becomes one instruction. The query is the evidence
requirement text. Instructions execute through the existing `Retriever`.

The layer is deterministic. It does not call an LLM and does not invent
government facts.

**Reason:** The planner states *what* evidence is required. Retrieval
needs an explicit, testable mapping from those requirements onto the
existing retrieval stack before evidence collection begins.

**Rejected:** Using the planner LLM to choose chunking, embedding, or
retrieval method. Adding BM25, hybrid retrieval, or reranking in this
layer.

**Follow-up (2026-08-23):** D024 adds MCP as a second retrieval method
in this layer. Vector remains the default. BM25, hybrid retrieval, and
reranking remain out of scope.

---

## D020 — Measured default retrieval configuration

**Status:** accepted  
**Date:** 2026-08-22

**Decision:** The Retrieval Strategy default configuration is:

- method: vector retrieval via the existing FAISS retriever
- chunking strategy: `section`
- embedding provider: `bge` (`BAAI/bge-base-en-v1.5`)
- K: 5

This is the strongest configuration from the 27-way experiment (D017).
The planner’s free-form `retrieval_strategy` string is stored on the
compiled plan but is not used to select this configuration.

**Reason:** Strategy selection should follow measured retrieval results,
not unconstrained LLM wording. Holding the configuration fixed keeps
later evidence-collection work comparable.

**Rejected:** Treating the planner `retrieval_strategy` field as an
executable retrieval program.

**Open:** The default may change after evidence collection and
sufficiency evaluation, not before those stages exist.

---

# 2026-08-22 — Evidence Collection

## D021 — Evidence Collection over retrieval instructions

**Status:** accepted  
**Date:** 2026-08-22

**Decision:** Add an Evidence Collection layer that executes a
`RetrievalPlan` through the existing retriever and converts each hit
into a structured `Evidence` object.

Each evidence item records document ID, chunk ID, source URL, title when
available, retrieved text, score, rank, and the evidence requirement it
supports. Retrieved text is copied from the chunk and is not rewritten.

**Reason:** Retrieval hits are ranked passages. Downstream sufficiency
checking needs those passages bound to the planner requirement they were
retrieved for, with official-source provenance intact.

**Rejected:** Inventing evidence text. Deduplicating, reranking, or
judging sufficiency in this layer. Calling an LLM to summarize hits.

**Open:** Sufficiency, conflict detection, and additional research remain
separate stages.

---

# 2026-08-22 — Evidence Sufficiency

## D022 — Deterministic evidence sufficiency

**Status:** accepted  
**Date:** 2026-08-22

**Decision:** Add an Evidence Sufficiency layer that judges a
`ResearchPlan` against an `EvidenceCollection` without an LLM.

A requirement is satisfied only when evidence associated with that
requirement contains substantial overlapping content terms from the
requirement text. Retrieval similarity scores are ignored. The overall
result is sufficient only if every requirement is satisfied. Missing or
empty evidence is insufficient.

The result records `sufficient`, satisfied requirements, unsatisfied
requirements, missing requirements, supporting evidence IDs, and a
reason. No answer is generated.

**Reason:** Ranked retrieval can return unrelated high-similarity
passages. Sufficiency must be conservative and inspect whether the
collected text can support each stated requirement.

**Rejected:** Treating top-K retrieval as automatically sufficient.
Using Groq or another LLM to judge support. Generating an answer in
this layer.

**Open:** Conflict detection, temporal freshness, and the additional
research loop remain separate.

---

# 2026-08-22 — Additional Research

## D023 — Bounded additional research on missing requirements

**Status:** accepted  
**Date:** 2026-08-22

**Decision:** When evidence sufficiency is insufficient and lists missing
requirements, run additional retrieval for those requirement strings
only. Merge new hits into the existing collection. Stop when the plan is
sufficient, when nothing remains missing, or after a maximum of 2
research rounds (initial collection plus one follow-up).

Queries are the missing evidence requirements. No LLM is used. Source
text is not rewritten. If still insufficient, the loop returns the
merged collection, the final sufficiency result, and the remaining
missing requirements.

**Reason:** Missing requirements are an explicit signal for another
retrieval pass. A small round limit prevents unbounded looping when the
corpus cannot support a requirement.

**Rejected:** Inventing new search queries. Using Groq to rewrite
follow-up questions. Retrying unrelated (collected but unsupported)
evidence as if it were missing. Unlimited research iterations.

**Follow-up:** D022’s open item for the additional-research loop is
closed by this decision. Conflict detection and answer synthesis remain
open.

---

# 2026-08-23 — MCP v1

## D024 — MCP as a second retrieval path into Evidence Collection

**Status:** accepted  
**Date:** 2026-08-23

**Decision:** Add MCP v1 as an additional retrieval option beside the
existing Vector RAG path. Retrieval Strategy may emit `vector` or `mcp`
instructions. Both paths produce `RetrievedEvidence` hits and enter the
existing Evidence Collection layer. Evidence Sufficiency and Additional
Research are unchanged.

MCP v1 is an in-process tool layer. It reuses HTTPX and the existing
HTML parser. It does not call an LLM. D025 later exposes the same tools
through the official MCP SDK.

Phase 1 tools:

1. `retrieve_official_information` — fetch the allowlisted u.ae Visit
   Visa hub
2. `extract_structured_values` — extract durations, amounts, and short
   visa-category labels that actually appear in that page text
3. `compare_values` — deterministic arithmetic and comparison from
   numbers in the requirement text

Method selection is deterministic. Vector remains the default for
ordinary indexed-evidence requirements. MCP is used when a requirement
asks for current official-page information, structured values, or a
calculation/comparison.

**Reason:** Some visit-visa questions need live official text, labeled
values, or numeric comparison that indexed chunks and an LLM calculator
should not provide. The existing evidence pipeline can consume those
results if they look like retrieval hits with provenance.

**Rejected:** Rewriting Vector RAG. Inventing unpublished government
APIs. Using Groq inside MCP. Expanding the allowlist beyond the existing
Visit Visa hub. End-to-end synthesis.

**Follow-up (2026-08-23):** D025 adds the official MCP Python SDK and a
stdio FastMCP server that wraps the same in-process tools. The research
pipeline still calls `call_tool`. D024’s rejection of the SDK is
superseded for the protocol layer only.

---

# 2026-08-23 — MCP protocol server

## D025 — Official MCP SDK stdio server wrapping existing tools

**Status:** accepted  
**Date:** 2026-08-23

**Decision:** Expose the existing MCP v1 tools through the official
Model Context Protocol Python SDK (`mcp` 1.28, FastMCP). The server
registers `retrieve_official_information`,
`extract_structured_values`, and `compare_values` and delegates each
call to `call_tool`. Tool logic is not duplicated.

Transport is **stdio**, FastMCP’s default, because local MCP hosts
start a server as a subprocess and speak JSON-RPC on stdin/stdout. No
HTTP port is required. Automated tests connect with the SDK in-memory
client session (`create_connected_server_and_client_session`).

The research pipeline (Retrieval Strategy → Evidence Collection) still
executes MCP instructions through `execute_mcp_instruction` →
`call_tool`. Protocol results use the same payload shape, so they can
be converted with `payload_to_tool_result` and
`to_retrieved_evidence`.

**Reason:** MCP v1 implemented the capabilities. Completing MCP means
those capabilities must be reachable as real MCP tools, not only as
Python functions.

**Rejected:** Rewriting the in-process tools. Adding Streamable HTTP in
this step. Adding the standalone Prefect `fastmcp` package. Adding new
government sources. Using an LLM.

**Open:** Whether Retrieval Strategy should later call tools only through
a protocol session instead of `call_tool` directly. Additional official
sources. Whether live MCP retrieval should join the retrieval benchmark.

---

# 2026-09-02 — Synthesis

## D026 — Evidence-grounded synthesis from collected evidence only

**Status:** accepted  
**Date:** 2026-09-02

**Decision:** Add a Synthesis layer that turns a `ResearchPlan` and an
`EvidenceCollection` into a `SynthesizedAnswer`. The synthesizer
receives already-collected evidence. It does not retrieve, search, or
fetch additional sources.

The LLM call reuses the existing Groq HTTPX client (`GroqPlannerClient`).
No new LLM SDK is added. Tests inject `complete=`. Live use reads
`GROQ_API_KEY` / `GROQ_MODEL` the same way as the planner. `.env` is
not loaded.

The model must return JSON with `answer` and `statements`. Each
statement cites one or more `evidence_id` values from the supplied
catalog (`chunk_id`). Unknown IDs, empty evidence, invalid JSON, and
failed LLM calls raise `SynthesisError`. Cited IDs and source URLs are
kept on `SynthesizedAnswer` for a later Citation Validation layer.

This is not the planner answering the question (D009). Planning still
stops at a `ResearchPlan`. Synthesis runs only after evidence has been
collected.

**Reason:** A grounded government answer must be produced from retrieved
passages with stable identifiers, not from a second retrieval pass
inside the generator.

**Rejected:** A new LLM SDK. Synthesis-owned retrieval. Wiring synthesis
into `conduct_research` in this step (end-to-end orchestration).
Citation validation. Rerunning the 27-way experiment.

**Follow-up (2026-09-02):** D028 gates synthesis on sufficiency inside
`run_research`. `synthesize_answer` itself still accepts any non-empty
collection. D027 adds citation validation.

---

# 2026-09-02 — Citation validation and orchestration

## D027 — Deterministic citation validation

**Status:** accepted  
**Date:** 2026-09-02

**Decision:** Add a Citation Validation layer that checks a
`SynthesizedAnswer` against the `EvidenceCollection` it was built from.
Each statement must cite collected `chunk_id` values, and each cited
passage must lexically support that statement using the existing
sufficiency overlap rule. `cited_source_urls` must match the cited
items. The layer does not retrieve or call an LLM.

**Reason:** Identifier presence is not enough. A statement can cite a
real passage that does not support the claim.

**Rejected:** LLM-based citation judging. Changing synthesis to perform
this check. Rerunning the 27-way experiment.

---

## D028 — End-to-end orchestration with a sufficiency gate

**Status:** accepted  
**Date:** 2026-09-02

**Decision:** Add `run_research` as the end-to-end orchestrator. It
calls the existing planner (when a question is given),
`conduct_research`, then synthesis and citation validation **only if**
sufficiency is true. Insufficient runs return an unpublished
`ResearchOutcome` with no synthesized answer. Invalid citations also
remain unpublished. `conduct_research` is not modified and does not
synthesize.

Live LLM calls reuse Groq via HTTPX. Tests inject `plan_complete` and
`synthesize_complete`. No new SDK.

**Reason:** The product flow requires a single path from question to
published answer without bypassing evidence sufficiency.

**Rejected:** Synthesizing from insufficient evidence. Folding synthesis
into `conduct_research`. New orchestration frameworks.

**Open:** Answer-level evaluation on the 15-question set.

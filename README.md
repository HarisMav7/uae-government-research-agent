# UAE Government Intelligence / Research Agent

Evidence-aware AI research system for real UAE government information.

This is not a generic chatbot. The long-term goal is reliable, evidence-backed government research: answers that can be checked against official sources.

The system is built incrementally against real government pages. Engineering choices follow a requirement, then an experiment, not a pre-selected stack.

Project memory:

- [`PROJECT_STATE.md`](PROJECT_STATE.md) — current truth
- [`DECISIONS.md`](DECISIONS.md) — settled choices
- [`FLOW.md`](FLOW.md) — implemented and planned flow

## Current use case

**Phase 1 — UAE Visit Visa Information**

Development and testing currently use **one** official UAE government Visit Visa page. Multiple sources are not implemented.

## Current Wednesday implementation

These pipelines exist today.

**Ingestion**

```
Official UAE Government Website
        ↓
HTTP Fetch
        ↓
HTML Parsing / Cleaning
        ↓
Source Metadata
        ↓
Raw Source Preservation
```

**Research planning**

```
Research Question
        ↓
Research Planner
        ↓
Structured Research Plan
```

Retrieval, embeddings, vector search, evidence evaluation, citation validation, and answer generation are not implemented.

## Current components

Package: `src/uae_government_research_agent/`

**Ingestion**

| Module | Role |
| --- | --- |
| `ingestion/source.py` | Configured Phase 1 URL and source name |
| `ingestion/fetcher.py` | HTTP GET via HTTPX; returns raw response content |
| `ingestion/parse.py` | Converts HTML into clean text with stdlib `html.parser` |
| `ingestion/document.py` | `CleanDocument` and `DocumentMetadata` |
| `ingestion/raw_store.py` | Writes original HTML bytes to disk |
| `ingestion/pipeline.py` | `ingest()`: fetch, preserve raw HTML, parse, attach metadata |

**Research Planner**

| Module | Role |
| --- | --- |
| `planner/plan.py` | `ResearchPlan` (`objective`, `evidence_requirements`, `retrieval_strategy`) |
| `planner/prompts.py` | Planner system prompt (plan research; do not answer) |
| `planner/groq_client.py` | Groq chat completions over HTTPX |
| `planner/planner.py` | `create_plan()`: call LLM, parse JSON, validate |
| `planner/errors.py` | `PlanningError` — stop; do not retrieve |

## Technologies currently used

- **Python** (`requires-python >= 3.10`)
- **HTTPX** — government-source fetch and Groq HTTP API
- **Python stdlib `html.parser`** — HTML cleaning
- **Groq API** — Research Planner LLM
- **GPT OSS 120B** (`openai/gpt-oss-120b`) — model used in the successful live planner test (selected with `GROQ_MODEL`)
- **unittest** — automated tests

Not implemented: LangGraph, FAISS, Pinecone, embeddings, vector databases, MCP, reranking, or agent frameworks.

## Current government source

Configured in `ingestion/source.py`:

- **Source:** The Official Platform of the UAE Government
- **URL:** [https://u.ae/en/information-and-services/visa-and-emirates-id/Types-of-visas/Visit-visa](https://u.ae/en/information-and-services/visa-and-emirates-id/Types-of-visas/Visit-visa)

This page was fetched over ordinary HTTP and returned complete server-rendered HTML (no browser automation).

**Day 1 finding:** it is a **listing/hub** page. The main content links to specific visit-visa categories. It is not a long-form requirements document. Ingestion does **not** follow or crawl those linked pages.

## Research Planner

**Input:** a research question (`str`)

**Output:** a `ResearchPlan`:

- `objective` — what research must establish
- `evidence_requirements` — information that must be obtained and verified
- `retrieval_strategy` — what should be retrieved to satisfy those requirements

The planner does not answer the question and does not retrieve sources. Groq is the current LLM provider. Output must be valid structured JSON before it becomes a `ResearchPlan`. Invalid output raises `PlanningError`; there is no invented fallback plan.

Live test (Wednesday): `create_plan("What documents are required for a UAE visit visa?")` succeeded with `openai/gpt-oss-120b`.

## Current execution flow

**Planner (implemented)**

```
Research Question
        ↓
Research Planner
        ↓
Groq
        ↓
Structured JSON
        ↓
ResearchPlan
```

**Ingestion (implemented)**

```
Government URL
        ↓
HTTPX Fetch
        ↓
Raw HTML
        ↓
HTML Parser
        ↓
CleanDocument + Metadata
        ↓
Raw Source Storage
```

These paths are separate. Ingestion does not call the planner; the planner does not fetch government pages.

## Target architecture — not yet fully implemented

This is the intended research architecture. It is a hypothesis to validate and refine with experiments.

```
Research Question
        ↓
Research Planner
        ↓
Evidence Requirements
        ↓
Retrieval Strategy
        ↓
Retrieval Layer
        ↓
Evidence Collection
        ↓
Evidence Evaluation
        ↓
Sufficient?
├── YES → Evidence Synthesis
└── NO  → Additional Research
        ↓
Citation Validation
        ↓
Answer
```

## Engineering philosophy

- Problem → Requirement → Decision → Implementation → Experiment → Measurement → Improvement
- Do not add technology without a justified requirement
- Every meaningful engineering decision should have a why
- Use real government data
- Preserve raw source material
- Preserve source metadata
- Treat evidence quality and citation correctness as first-class concerns
- Prefer measurable experiments over assumptions
- Avoid premature complexity

## Current status

Completed:

- [x] Repository bootstrap
- [x] Official UAE source inspection
- [x] HTTP ingestion
- [x] HTML parsing
- [x] Clean document representation
- [x] Source metadata
- [x] Raw source preservation
- [x] Research Planner
- [x] Groq integration
- [x] Structured planner validation
- [x] Automated tests
- [x] Live Research Planner test

Not yet implemented:

- [ ] Chunking
- [ ] Embeddings
- [ ] Vector retrieval
- [ ] Retrieval evaluation
- [ ] Reranking experiment
- [ ] MCP
- [ ] Evidence evaluation
- [ ] Sufficiency loop
- [ ] Additional research
- [ ] Citation validation
- [ ] End-to-end answer generation

## Development / testing

Python 3.10 or newer.

```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -e .
python -m unittest discover -s tests -v
```

The Git Bash activate path above is for Windows. `.env` is **not** loaded automatically. For live Groq calls, `GROQ_API_KEY` must be in the **process environment**. `GROQ_MODEL` selects the Groq model (the live Wednesday test used `openai/gpt-oss-120b`). Do not commit secrets.

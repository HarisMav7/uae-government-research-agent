# Project state

Overwrite this file in place. It is the current truth, not a changelog.

**Last updated:** 2026-09-02

## Phase

**Phase 1 — UAE Visit Visa Information**

## Current stage

**Citation validation and end-to-end orchestration implemented**

## What this project is

An evidence-aware AI research system for real UAE government information.

The system is designed to answer government-policy and public-service
questions using authoritative sources while explicitly reasoning about:

- what evidence is required
- where that evidence should be retrieved from
- whether retrieved evidence is sufficient
- conflicting or temporal information
- source authority and citation correctness
- additional research when evidence is insufficient

The project is not a generic chatbot. Product flow is defined in `FLOW.md`.
Technical decisions are recorded in `DECISIONS.md`.

---

## Completed

### Repository and ingestion foundation

- Repository bootstrap
- Official UAE government source inspection
- HTTPX-based source fetching
- Standard-library HTML parsing
- Clean document generation
- Source metadata preservation
- Raw HTML preservation
- Automated ingestion tests

### Research planning

- Research Planner
- Groq HTTP API integration through HTTPX
- Structured `ResearchPlan` output
- Planner output validation
- Planner failure handling
- Successful live planner test

### Evaluation corpus

- 15 real UAE government research questions
- 8 unique official UAE government source URLs
- Evidence locator for every evaluation question
- Offline evaluation dataset under `evaluation/questions.json`
- Offline evaluation corpus under `data/processed/eval_corpus.json`
- Preserved raw HTML under `data/raw/eval/`
- Corpus validation completed successfully

Validation confirms:

- all 15 question source URLs exist in the corpus
- all 15 evidence locator quotes occur in their corresponding source
  documents

### Chunking

Implemented and evaluated nine chunking strategies:

- fixed length
- sentence
- paragraph
- semantic
- section
- sliding window
- hybrid
- structured
- document specific

### Local embeddings

Implemented three local embedding providers:

- `sentence-transformers/all-MiniLM-L6-v2`
- `intfloat/e5-base-v2`
- `BAAI/bge-base-en-v1.5`

Models are loaded locally through Sentence Transformers. The retrieval
experiment does not require a paid embedding API.

### Vector store and retrieval

- FAISS vector store
- Inner-product similarity over L2-normalized embeddings
- Retrieval interface
- Evidence-aware retrieval hits
- Top-K retrieval
- Retrieval metadata preservation

### Retrieval evaluation

Implemented an offline retrieval evaluator using the real UAE government
evaluation dataset.

Current metrics:

- Hit@K
- Recall@K
- Precision@K
- MRR
- Coverage

The evaluator requires both:

1. the canonical official source URL to match the expected source URL
2. the expected evidence quote to occur in the retrieved chunk

This prevents unofficial pages containing similar text from being counted
as successful evidence retrieval.

### Controlled retrieval experiment

Completed the full **9 × 3 = 27 configuration experiment**:

- 9 chunking strategies
- 3 embedding models
- 15 evaluation questions
- K=5
- identical evaluation corpus and scoring protocol

Results are stored in:

- `experiments/results/chunking-x-embedding-27.json`
- `experiments/results/chunking-x-embedding-27.csv`

### Retrieval strategy

Implemented a deterministic Retrieval Strategy layer between the Research
Planner and the existing retriever.

- One retrieval instruction per evidence requirement
- Query text is the evidence requirement
- Retrieval configuration is the measured default: section chunking, BGE,
  vector top-K=5
- The planner’s free-form `retrieval_strategy` string is preserved but does
  not select chunking, embedding, or retrieval method
- Instructions execute through the existing `Retriever`
- No LLM is used for strategy selection

### Evidence collection

Implemented a collection layer that executes retrieval-strategy instructions
and converts hits into structured `Evidence` objects.

Each item preserves:

- document ID
- chunk ID
- source URL
- title when present
- retrieved text unchanged
- retrieval score and rank
- the evidence requirement it was collected for

Collection reuses `execute_retrieval_plan` and the existing `Retriever`.
It does not invent or rewrite source text.

### Evidence sufficiency

Implemented a deterministic sufficiency check over collected evidence.

- `sufficient` is true only when every plan requirement is supported
- A requirement is supported only by associated evidence whose text
  shares substantial content terms with that requirement
- Retrieval score is ignored, so unrelated high-similarity hits do not
  count
- Missing or empty evidence is insufficient
- The result lists satisfied and unsatisfied requirements, missing
  requirements, supporting evidence IDs, and a reason
- No LLM is used and no answer is generated

### Additional research

Implemented a bounded research loop (`conduct_research`).

- First pass uses the full research plan
- If sufficiency is insufficient and requirements are missing, retrieve
  again using only those missing requirement strings as queries
- Previously collected evidence is preserved and merged
- Maximum rounds default to 2 (initial pass plus one follow-up)
- If still insufficient, the run stops and exposes remaining missing
  requirements
- No LLM and no invented queries

### MCP v1

Implemented an in-process MCP retrieval path beside Vector RAG, plus an
official Model Context Protocol server that exposes the same tools.

- Retrieval Strategy may emit `vector` or `mcp` instructions
- Default remains vector (section + BGE, K=5)
- MCP is selected for live official-page needs, structured-value
  extraction, or deterministic comparison/calculation
- Phase 1 official source is the existing u.ae Visit Visa hub
- Three tools: retrieve official information, extract structured values,
  compare/calculate values
- MCP hits convert into the existing `RetrievedEvidence` / `Evidence`
  objects and then use Evidence Sufficiency and Additional Research
  unchanged
- Official MCP Python SDK (`mcp` 1.28, FastMCP) exposes those same tools
  over the Model Context Protocol
- Process transport is **stdio** for local MCP hosts. Tests use the SDK
  in-memory client session
- Research retrieval still calls `call_tool`; the server delegates to
  that same function and does not copy tool logic
- No LLM is used in MCP

### Synthesis

Implemented an evidence-grounded answer layer over collected evidence.

- `synthesize_answer(research_plan, collection)` produces a
  `SynthesizedAnswer`
- The synthesizer does not retrieve, search, or fetch sources
- Groq is called through the existing HTTPX client (`GroqPlannerClient`)
- Model output is JSON: an `answer` plus `statements` bound to
  collected `chunk_id` values (`evidence_id`)
- `cited_evidence_ids` and `cited_source_urls` are retained for later
  citation validation
- Empty collections, invalid JSON, unknown evidence IDs, and failed
  LLM calls raise `SynthesisError`
- `run_research` calls synthesis only after evidence is sufficient

### Citation validation

Implemented a deterministic check over synthesized statements.

- `validate_citations(answer, collection)` checks each statement’s
  `evidence_ids` against collected `chunk_id` values
- Cited passage text must lexically support the statement (same
  conservative overlap rule as sufficiency)
- `cited_source_urls` must match the cited evidence
- Unknown IDs, unsupported claims, and URL mismatches are invalid
- No LLM and no retrieval

### End-to-end orchestration

Implemented `run_research`, which connects the existing layers:

1. Research Planner (`create_plan`) when a question is supplied
2. Additional research loop (`conduct_research`)
3. Sufficiency gate — if insufficient, do not synthesize
4. Synthesis from collected evidence
5. Citation validation
6. Publish the answer only when citations are valid

`conduct_research` is unchanged. Invalid citations keep the synthesized
draft but do not publish it.

---

## Current retrieval result

The strongest configuration in the current controlled experiment is:

**Section chunking + BGE (`BAAI/bge-base-en-v1.5`)**

| Metric | Score |
|---|---:|
| Hit@5 | 0.9333 |
| Recall@5 | 0.9333 |
| Precision@5 | 0.2267 |
| MRR | 0.7722 |
| Coverage | 0.9333 |

This measured configuration is the current default for the Retrieval
Strategy layer. End-to-end answer quality has not been scored on the
15-question evaluation set.

---

## What does not exist yet

- End-to-end answer-level evaluation (groundedness, citation correctness
  metrics on the 15-question set)
- Hybrid / BM25 / reranked retrieval
- MCP beyond the Visit Visa allowlist / additional official APIs
- Streamable HTTP MCP hosting (stdio is the implemented transport)

## Next task

**Answer-level evaluation** — score published answers for groundedness
and citation correctness on the existing evaluation questions, without
changing the retrieval benchmark.

## Blockers

None.

---

## Current architecture

```text
Research Question
        │
        ▼
 Research Planner
        │
        ▼
Evidence Requirements
        │
        ▼
 Retrieval Strategy
        │
        ├───────────────┬───────────────┐
        ▼               ▼
 Vector RAG           MCP v1
 (FAISS, section      (in-process tools +
  + BGE, K=5)          official MCP stdio server
                       wrapping the same tools)
        │               │
        └───────┬───────┘
                ▼
        Evidence Collection
        │
        ▼
   Evidence Sufficiency
        │
        ▼
 Additional Research Loop (max 2 rounds)
        │
        ▼
      Synthesis  (only if sufficient; Groq HTTPX)
        │
        ▼
   Citation Validation  (deterministic)
        │
        ▼
   Published answer + citations
```

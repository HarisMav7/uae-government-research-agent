# UAE Government Evidence-Aware Research Agent

An evidence-aware research system for answering questions about UAE government
policies, visas, and public services from **authoritative official sources**.

Retrieval alone is not enough. The agent plans what evidence is required,
retrieves it, checks whether it is sufficient, synthesizes only from collected
passages, and publishes an answer only after citation checks pass.

This is not a generic chatbot. Current truth lives in `PROJECT_STATE.md`.
Product flow is in `FLOW.md`. Technical choices are in `DECISIONS.md`.

---

## Architecture

Phase 1 is **UAE visit visa information**. End-to-end entry point: `run_research`.

```text
Research Question
        │
        ▼
 Research Planner          Groq via HTTPX (no Groq SDK)
        │
        ▼
 Retrieval Strategy        one instruction per evidence requirement
        │
        ├──────────────┬──────────────┐
        ▼              ▼
 Vector RAG          MCP v1
 section + BGE       official page / extract / calculate
 K=5                 in-process tools + stdio FastMCP server
        │              │
        └──────┬───────┘
               ▼
     Evidence Collection
               ▼
    Evidence Sufficiency
               ▼
 Additional Research       max 2 rounds; missing requirements only
               ▼
        Synthesis          only if sufficient; collected evidence only
               ▼
  Citation Validation      deterministic; no LLM
               ▼
 Published answer + citations
```

Insufficient evidence does **not** produce an answer. Invalid citations keep
the draft unpublished.

---

## What is implemented

| Layer | Behavior |
| --- | --- |
| Ingestion | HTTPX fetch, stdlib HTML parse, raw HTML preserved |
| Planner | Question → `ResearchPlan` (objective, requirements, strategy text) |
| Chunking | Nine strategies (fixed, sentence, paragraph, semantic, section, sliding window, hybrid, structured, document-specific) |
| Embeddings | Local MiniLM, E5, and BGE via Sentence Transformers |
| Vector store | FAISS inner product over L2-normalized vectors |
| Retrieval strategy | Deterministic compiler; measured default is section + BGE, K=5 |
| MCP v1 | `retrieve_official_information`, `extract_structured_values`, `compare_values`; Visit Visa hub allowlist |
| Evidence | Hits become `Evidence` with provenance and requirement association |
| Sufficiency | Conservative lexical support; retrieval score is ignored |
| Additional research | `conduct_research`; follow-up queries are missing requirement strings |
| Synthesis | Groq HTTPX; JSON answer + statements bound to `chunk_id` |
| Citations | Cited IDs must exist; cited text must support the statement |
| Orchestration | `run_research` connects the layers and enforces the sufficiency gate |

---

## Key engineering decisions

- **Measure retrieval before generating answers.** A 9×3 experiment on a fixed
  official corpus selected the default vector configuration.
- **Hits must match official URL and verbatim evidence quote**, not semantic
  similarity alone.
- **Planner does not answer the question** (D009). Synthesis runs after evidence
  is collected (D026).
- **Groq is called with HTTPX.** No Groq SDK. `.env` is not loaded; use
  `GROQ_API_KEY` and optional `GROQ_MODEL`.
- **MCP is a second retrieval path**, not a rewrite of Vector RAG. The official
  `mcp` SDK exposes the same tools over stdio.
- **Sufficiency and citations are deterministic.** No LLM judge.

---

## Measured retrieval result

Controlled experiment: **9 chunkers × 3 embeddings = 27 configurations**,
15 real questions, 8 official source documents, K=5. Results:

- `experiments/results/chunking-x-embedding-27.json`
- `experiments/results/chunking-x-embedding-27.csv`

**Default configuration: section chunking + `BAAI/bge-base-en-v1.5`**

| Metric | Score |
| --- | ---: |
| Hit@5 | 0.9333 |
| Recall@5 | 0.9333 |
| Precision@5 | 0.2267 |
| MRR | 0.7722 |
| Coverage | 0.9333 |

A hit requires the canonical official source URL **and** the expected evidence
quote in the retrieved chunk. End-to-end answer quality on this set has not
been scored yet.

Evaluation data:

- Questions: `evaluation/questions.json`
- Corpus: `data/processed/eval_corpus.json`
- Raw HTML: `data/raw/eval/`

Sources include u.ae and GDRFA Dubai visit-visa pages.

---

## Tech stack

| Area | Choice |
| --- | --- |
| Language | Python 3.10+ |
| HTTP | HTTPX |
| HTML | Standard library `html.parser` |
| Embeddings | Sentence Transformers (local) |
| Vector search | FAISS (`faiss-cpu`) |
| MCP | Official Python SDK (`mcp` 1.28, FastMCP, stdio) |
| LLM | Groq Chat Completions API via HTTPX |
| Tests | `unittest` (158 tests; 27-way run is excluded as an experiment) |

---

## Project structure

```text
uae-government-research-agent/
├── src/uae_government_research_agent/
│   ├── ingestion/      fetch, parse, preserve raw HTML
│   ├── planner/        ResearchPlan + Groq HTTPX client
│   ├── chunking/       nine strategies
│   ├── embeddings/     MiniLM / E5 / BGE
│   ├── vectorstore/    FAISS
│   ├── retrieval/      top-K Retriever
│   ├── strategy/       retrieval instructions
│   ├── mcp/            tools + stdio server
│   ├── evidence/       collection + provenance
│   ├── sufficiency/    requirement support checks
│   ├── research/       additional research + run_research
│   ├── synthesis/      grounded answer from evidence
│   ├── citations/      statement-to-evidence validation
│   ├── evaluation/     Hit@K, Recall, Precision, MRR, coverage
│   └── experiments/    27-way runner
├── evaluation/questions.json
├── data/processed/eval_corpus.json
├── data/raw/eval/
├── experiments/results/
├── tests/
├── FLOW.md
├── DECISIONS.md
└── PROJECT_STATE.md
```

---

## Setup

Python 3.10+ recommended.

```bash
python -m venv .venv
```

Windows: `.venv\Scripts\activate`  
macOS/Linux: `source .venv/bin/activate`

```bash
pip install -e .
python -m unittest discover -s tests -v
```

Planner and synthesis need Groq in the process environment (not loaded from
`.env`):

```bash
set GROQ_API_KEY=...          # Windows cmd
$env:GROQ_API_KEY="..."       # PowerShell
export GROQ_API_KEY=...       # macOS/Linux
```

Optional: `GROQ_MODEL` (default `llama-3.3-70b-versatile`).

MCP stdio server:

```bash
python -m uae_government_research_agent.mcp.server
```

Offline 27-way retrieval experiment (downloads local embedding models; does
not call Groq):

```bash
python -m uae_government_research_agent.experiments
```

---

## Current scope

- Phase 1: UAE visit visa information
- Vector default: section + BGE, top-K=5
- MCP Phase 1: allowlisted u.ae Visit Visa hub only
- Synthesis and citations are implemented; `run_research` is the orchestrator
- `conduct_research` still stops at evidence + sufficiency (no synthesis)

---

## Limitations and next work

**Limitations**

- Evaluation set is 15 questions and 8 official documents (visit-visa domain)
- Retrieval benchmark scores evidence location, not generated answers
- Semantic chunking uses a lexical boundary detector, not embedding breaks
- FAISS uses exact inner-product search (no ANN, BM25, hybrid, or rerank)
- MCP is not part of the 27-way benchmark; transport is stdio only
- Citation validation is conservative lexical overlap, not an LLM judge
- Conflict and temporal evidence handling is not implemented

**Next**

- Answer-level evaluation (groundedness and citation correctness) on the
  existing questions, without changing the retrieval experiment
- Additional official sources and optional Streamable HTTP MCP hosting
- Hybrid / lexical retrieval if measured retrieval quality requires it

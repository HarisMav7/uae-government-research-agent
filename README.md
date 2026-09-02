# UAE Government Evidence-Aware Research Agent 🇦🇪

An evidence-aware **Agentic RAG research system** for answering questions about UAE government policies, visas, and public services using authoritative government sources.

The project focuses on a core problem in enterprise and government RAG systems:

> **Retrieving information is not enough. A research agent must determine what evidence is required, retrieve the right evidence, evaluate whether that evidence is sufficient, handle conflicting or temporal information, and produce answers that can be traced back to authoritative sources.**

The system combines document ingestion, multi-strategy chunking, local embedding models, FAISS retrieval, retrieval evaluation, evidence validation, and an agentic research architecture designed for iterative evidence collection.

---

## Project Overview

Government information is highly structured, frequently updated, and distributed across multiple official portals.

A conventional RAG pipeline typically follows:

```text
Question
   ↓
Embedding
   ↓
Vector Search
   ↓
LLM
   ↓
Answer
```

This approach can retrieve semantically similar text, but semantic similarity alone does not guarantee that the retrieved evidence:

* comes from an authoritative source,
* directly supports the claim being made,
* is sufficient to answer the question,
* represents the latest available policy,
* or resolves conflicts between sources.

This project investigates an **evidence-aware alternative**:

```text
User Question
      ↓
Research Planning
      ↓
Evidence Requirements
      ↓
Retrieval Strategy
      ↓
Evidence Collection
      ↓
Evidence Sufficiency
      ↓
Additional Research
      ↓
Evidence Validation
      ↓
Grounded Answer + Citations
```

The research begins with a controlled retrieval benchmark and progressively extends the system toward agentic evidence-aware research.

---

## Research Objectives

The project investigates how retrieval quality changes when different components of a RAG pipeline are systematically varied.

The initial controlled experiment evaluates:

* **9 chunking strategies**
* **3 embedding models**
* **27 total configurations**
* **15 real UAE government questions**
* **8 official government source documents**
* **FAISS similarity retrieval**
* **Hit@5, Recall@5, Precision@5, MRR, and coverage**

The objective is not to assume that a particular chunking strategy or embedding model is best, but to **measure the alternatives on the same corpus and query set**.

This provides an empirical basis for subsequent architecture decisions.

---

## Key Features

* Official UAE government source ingestion
* Reproducible document processing pipeline
* Multiple document chunking strategies
* Local embedding models with no paid embedding API
* FAISS vector similarity search
* Deterministic chunk identifiers and metadata
* Evidence-aware retrieval evaluation
* Controlled 27-way chunking × embedding experiment
* Deterministic retrieval strategy from planner evidence requirements
* Evidence collection with source provenance and requirement association
* Deterministic evidence sufficiency over collected passages
* Bounded additional research for missing evidence requirements
* MCP v1 official-page retrieval, structured extract, and deterministic calculation
* Official MCP stdio server (Python SDK FastMCP) wrapping those tools
* Evidence-grounded synthesis from collected evidence (no retrieval)
* Deterministic citation validation of statement-to-evidence references
* End-to-end orchestration with a sufficiency gate
* Offline evaluation corpus
* Canonical-source validation
* Evidence quote matching
* Retrieval metrics including MRR and Hit@K
* Modular architecture for future agentic research
* Comprehensive automated test suite

---

# Architecture

## Current Retrieval Architecture

```text
                ┌──────────────────────────┐
                │ UAE Government Sources   │
                │ u.ae / GDRFA / Official  │
                └────────────┬─────────────┘
                             │
                             ▼
                ┌──────────────────────────┐
                │      Ingestion Layer     │
                │ Fetch → Preserve → Parse │
                └────────────┬─────────────┘
                             │
                             ▼
                ┌──────────────────────────┐
                │    Chunking Layer        │
                │      9 Strategies        │
                └────────────┬─────────────┘
                             │
                             ▼
                ┌──────────────────────────┐
                │    Embedding Layer       │
                │ MiniLM / E5 / BGE        │
                └────────────┬─────────────┘
                             │
                             ▼
                ┌──────────────────────────┐
                │      FAISS Index         │
                │     Inner Product        │
                └────────────┬─────────────┘
                             │
                             ▼
                ┌──────────────────────────┐
                │      Retriever           │
                │        Top-K              │
                └────────────┬─────────────┘
                             │
                             ▼
                ┌──────────────────────────┐
                │ Retrieval Evaluation     │
                │ Hit@K / Recall / MRR     │
                └──────────────────────────┘
```

## Evidence-Aware Research Architecture

The retrieval layer forms the foundation for a broader research agent:

```text
                         User Question
                              │
                              ▼
                    ┌───────────────────┐
                    │ Research Planner  │
                    └─────────┬─────────┘
                              │
                              ▼
                 ┌────────────────────────┐
                 │ Evidence Requirements  │
                 └────────────┬───────────┘
                              │
                              ▼
                 ┌────────────────────────┐
                 │ Retrieval Strategy     │
                 │ Vector or MCP          │
                 └────────────┬───────────┘
                              │
                 ┌────────────┴────────────┐
                 ▼                         ▼
        ┌─────────────────┐      ┌─────────────────┐
        │ Vector RAG      │      │ MCP v1          │
        │ section + BGE   │      │ official page / │
        └────────┬────────┘      │ structured /    │
                 │               │ calculation     │
                 │               └────────┬────────┘
                 └────────────┬───────────┘
                              ▼
                 ┌────────────────────────┐
                 │ Evidence Collection    │
                 └────────────┬───────────┘
                              │
                              ▼
                 ┌────────────────────────┐
                 │ Evidence Sufficiency   │
                 └────────────┬───────────┘
                              │
                    ┌─────────┴─────────┐
                    │                   │
                 Sufficient          Insufficient
                    │                   │
                    │                   ▼
                    │          Additional Research
                    │                   │
                    ▼                   ▼
                 Synthesis         Stop if still
                    │              insufficient
                    ▼
           Citation Validation
                    │
                    ▼
             Grounded Response
             + Source Citations
```

The architecture is designed around **evidence sufficiency rather than retrieval completion**. Retrieval returning documents does not automatically mean that research is complete.

---

# Technology Stack

| Layer               | Technology                                   |
| ------------------- | -------------------------------------------- |
| Language            | Python                                       |
| Document Ingestion  | Custom ingestion pipeline                    |
| HTML Parsing        | BeautifulSoup                                |
| Document Processing | Custom chunking framework                    |
| Embeddings          | Sentence Transformers                        |
| Embedding Models    | MiniLM, E5, BGE                              |
| Vector Search       | FAISS                                        |
| Similarity          | Normalized Inner Product / Cosine Similarity |
| Retrieval           | Custom retrieval layer                       |
| Retrieval Strategy  | Deterministic compiler: vector (measured default) or MCP v1 |
| MCP                 | Official `mcp` 1.28 FastMCP server, stdio transport        |
| Synthesis           | Groq via existing HTTPX client; collected evidence only    |
| Citation Validation | Deterministic statement-to-evidence checks                 |
| Orchestration       | `run_research` with sufficiency gate                       |
| Evaluation          | Custom offline retrieval evaluator           |
| Dataset             | Official UAE government sources              |
| Testing             | Python `unittest`                            |
| LLM                 | Groq / Llama-based generation layer          |
| Agent Architecture  | Planner + Retrieval + Evidence Research      |
| Source Domain       | UAE Government / GDRFA                       |

Embedding generation and retrieval experimentation are performed locally to avoid dependency on paid embedding APIs.

---

# Data Sources

The evaluation corpus is built exclusively from official UAE government sources.

Sources currently represented include:

* UAE Government Portal (`u.ae`)
* General Directorate of Residency and Foreigners Affairs – Dubai (GDRFA Dubai)
* Official visa and residency information
* Official tourism and visit visa information
* Official government eligibility and requirements information

The evaluation corpus contains:

**8 unique official source documents**

These documents correspond to the official URLs referenced by the evaluation dataset.

Raw HTML is preserved separately to maintain source fidelity and allow structural information such as headings and tables to be retained during processing.

---

# Evaluation Dataset

The retrieval benchmark uses a fixed set of:

**15 real UAE government questions**

The same question set is used across all configurations to ensure a controlled comparison.

Each question contains:

* Question text
* Official source URL
* Evidence locator
* Evidence quote

The evidence quote provides a deterministic reference for validating whether retrieval returned the actual supporting evidence.

### Example Evaluation Concept

```text
Question
   ↓
Expected Official Source
   ↓
Expected Evidence Quote
   ↓
Top-K Retrieved Chunks
   ↓
Source + Evidence Validation
```

This prevents a configuration from being considered successful merely because it retrieves semantically similar text from an unrelated source.

---

# Document Ingestion

The ingestion pipeline follows:

```text
Official URL
    ↓
HTTP Fetch
    ↓
Raw Source Preservation
    ↓
HTML Parsing
    ↓
Clean Document
    ↓
Metadata
    ↓
Chunking
```

Each processed document preserves metadata including:

* `document_id`
* source URL
* title
* source
* access time
* cleaned text
* raw HTML
* raw source path

The evaluation corpus is stored at:

```text
data/processed/eval_corpus.json
```

Raw HTML is preserved under:

```text
data/raw/eval/
```

The corpus validation confirms:

* all 15 evaluation question URLs exist in the corpus
* all 15 evidence quotes exist in their corresponding official documents

---

# Chunking Layer

The system implements a modular chunking framework through a common `Chunker` protocol.

The current experiment evaluates nine strategies:

| Strategy          | Description                                          |
| ----------------- | ---------------------------------------------------- |
| Fixed Length      | Character-based fixed-size chunks                    |
| Sentence          | Sentence-level segmentation                          |
| Paragraph         | Paragraph-boundary segmentation                      |
| Semantic          | Semantic boundary detection                          |
| Section           | Heading and section-aware segmentation               |
| Sliding Window    | Fixed-size overlapping windows                       |
| Hybrid            | Combination of chunking approaches                   |
| Structured        | Structure-aware handling of tables and HTML elements |
| Document Specific | Document-type-aware chunking                         |

Each chunk contains deterministic metadata including:

```text
source
title
url
access_time
source_document_id
strategy
section
chunk_id
```

Chunk IDs follow the deterministic format:

```text
{document_id}::{strategy}::{index}
```

This allows experiments to be reproduced and compared without ambiguity.

---

# Semantic Chunking

Semantic chunking is implemented behind an abstraction:

```text
SemanticBoundaryDetector
```

The current default implementation uses lexical overlap for deterministic offline experimentation.

The architecture allows an embedding-based semantic boundary detector to be introduced without changing the surrounding chunking interface.

This separation allows chunking research to evolve independently from the retrieval and indexing layers.

---

# Embedding Layer

Three local embedding models are evaluated:

### 1. MiniLM

```text
sentence-transformers/all-MiniLM-L6-v2
```

* 384 dimensions
* Lightweight retrieval baseline
* Low computational overhead

### 2. E5

```text
intfloat/e5-base-v2
```

* 768 dimensions
* Strong semantic retrieval candidate
* Uses task-specific query/document prefixes

```text
query: ...
passage: ...
```

### 3. BGE

```text
BAAI/bge-base-en-v1.5
```

* 768 dimensions
* Retrieval-oriented embedding model
* Query-side instruction/prefix handling

All three models use L2 normalization by default.

This allows FAISS inner-product similarity to approximate cosine similarity consistently across models.

---

# FAISS Retrieval

The vector store uses:

```text
FAISS IndexFlatIP
```

Embeddings are L2-normalized before indexing.

Therefore:

```text
Inner Product ≈ Cosine Similarity
```

The retrieval layer exposes a simple top-K interface and returns ranked evidence chunks together with their metadata and similarity scores.

The vector store is intentionally kept modular so alternative retrieval strategies can be evaluated independently in later stages.

---

# 27-Way Retrieval Experiment

The central controlled experiment evaluates:

```text
9 Chunking Strategies
            ×
3 Embedding Models
            =
27 Configurations
```

Every configuration uses:

* the same 8 official documents
* the same 15 questions
* the same evaluation evidence
* FAISS retrieval
* `K = 5`
* the same evaluation methodology

This isolates the effect of chunking and embedding choices.

---

# Retrieval Evaluation Methodology

A retrieved chunk is considered a successful hit only when:

1. Its canonical official URL matches the question's expected `source_url`
2. Its text contains the expected `evidence_locator.quote`

An unofficial page containing the same text does **not** count as a successful retrieval.

This makes the benchmark explicitly **source-aware and evidence-aware**.

## Metrics

### Hit@K

Percentage of questions for which the required evidence appears in the top K results.

### Recall@K

Binary evidence retrieval recall across the evaluation questions.

### Precision@K

Proportion of retrieved top-K chunks that satisfy the evidence hit criterion.

### MRR

Mean Reciprocal Rank of the first valid evidence hit.

### Coverage

Percentage of questions for which valid supporting evidence was retrieved.

---

# Experimental Results

The 27-way experiment was executed using the real UAE government evaluation corpus.

## Best Configuration

The strongest configuration in the benchmark was:

```text
Chunking:   Section
Embedding:  BGE
Model:      BAAI/bge-base-en-v1.5
K:          5
```

### Retrieval Performance

| Metric      |      Score |
| ----------- | ---------: |
| Hit@5       | **0.9333** |
| Recall@5    | **0.9333** |
| Precision@5 | **0.2267** |
| MRR         | **0.7722** |
| Coverage    | **0.9333** |

The configuration successfully retrieved supporting evidence for **14 of 15 questions** within the top five results.

---

## Top Configurations

| Rank | Chunking       | Embedding |      Hit@5 |        MRR |
| ---: | -------------- | --------- | ---------: | ---------: |
|    1 | Section        | BGE       | **93.33%** | **0.7722** |
|    2 | Fixed Length   | E5        |     86.67% |     0.6389 |
|    3 | Fixed Length   | BGE       |     86.67% |     0.7467 |
|    4 | Section        | E5        |     86.67% |     0.6133 |
|    5 | Sliding Window | E5        |     80.00% |     0.5356 |
|    6 | Structured     | BGE       |     80.00% |     0.6222 |

### Key Observation

The benchmark demonstrates that **chunking strategy materially affects retrieval quality**.

Section-aware chunking produced the strongest result despite generating substantially fewer chunks than several other strategies.

This is particularly relevant for government websites because their information is frequently organized using headings, subsections, eligibility sections, requirements, and procedural categories.

The experiment therefore provides empirical support for using document structure as an important retrieval signal for this corpus.

---

# Why Section-Based Chunking Performs Well

Government policy pages are generally not arbitrary blocks of prose.

Information is organized around concepts such as:

```text
Eligibility
Requirements
Documents Required
Application Process
Validity
Fees
Conditions
Exceptions
```

Section-aware chunking preserves these natural information boundaries.

This reduces the probability that a requirement is separated from the heading or contextual information that explains it.

The experiment confirms that this structural advantage translates into stronger retrieval performance on the current evaluation benchmark.

---

# Why BGE Performs Well

The BGE embedding model produced the strongest overall result when combined with section-based chunking.

Its retrieval-oriented representation is well suited to semantic matching between:

```text
User Question
        ↕
Government Policy Evidence
```

The experiment also demonstrates why embedding selection should not be treated independently from chunking.

The best result was not simply:

```text
Best Embedding
```

but:

```text
Best Chunking × Best Embedding
```

The interaction between document segmentation and representation quality is therefore an explicit part of the research.

---

# Reproducibility

The entire retrieval benchmark can be executed offline once the three embedding models are available locally.

Run:

```bash
python -m uae_government_research_agent.experiments
```

Results are written to:

```text
experiments/results/chunking-x-embedding-27.json
experiments/results/chunking-x-embedding-27.csv
```

The experiment does not require a paid embedding API.

The models are loaded locally through Sentence Transformers.

---

# Testing

The project maintains automated tests across the ingestion, planning, chunking, embedding, retrieval, corpus, and experiment layers.

Run the complete suite:

```bash
python -m unittest discover -s tests -v
```

The current test suite contains:

```text
158 automated tests
```

The tests cover:

* ingestion behavior
* planner behavior
* chunking strategies
* semantic chunking abstraction
* embedding providers
* embedding normalization
* vector store behavior
* retrieval
* evaluation metrics
* evaluation corpus validation
* experiment runner behavior
* retrieval strategy
* evidence collection
* evidence sufficiency
* additional research
* MCP v1 tools and evidence integration
* official MCP protocol server (stdio / in-memory session)
* evidence-grounded synthesis
* citation validation
* end-to-end orchestration

The full 27-way experiment is intentionally excluded from the unit test suite because it requires loading the actual embedding models and is treated as an experimental workload rather than a unit test.

---

# Project Structure

```text
uae-government-research-agent/
│
├── src/
│   └── uae_government_research_agent/
│       │
│       ├── ingestion/
│       │   └── ...
│       │
│       ├── planner/
│       │   └── ...
│       │
│       ├── chunking/
│       │   ├── chunk.py
│       │   ├── protocol.py
│       │   ├── strategies.py
│       │   ├── semantic.py
│       │   ├── text_units.py
│       │   ├── html_structure.py
│       │   ├── assemble.py
│       │   ├── ids.py
│       │   └── errors.py
│       │
│       ├── embeddings/
│       │   ├── backend.py
│       │   ├── providers.py
│       │   ├── factory.py
│       │   ├── chunks.py
│       │   ├── normalize.py
│       │   ├── device.py
│       │   ├── types.py
│       │   └── errors.py
│       │
│       ├── vectorstore/
│       │   ├── faiss_store.py
│       │   ├── protocol.py
│       │   ├── hits.py
│       │   └── errors.py
│       │
│       ├── retrieval/
│       │   ├── retriever.py
│       │   ├── evidence.py
│       │   └── errors.py
│       │
│       ├── mcp/
│       │   ├── tools.py
│       │   ├── server.py
│       │   ├── protocol.py
│       │   ├── select.py
│       │   ├── convert.py
│       │   └── ...
│       │
│       ├── synthesis/
│       │   ├── synthesize.py
│       │   ├── result.py
│       │   ├── prompts.py
│       │   └── errors.py
│       │
│       ├── citations/
│       │   ├── validate.py
│       │   ├── result.py
│       │   └── errors.py
│       │
│       ├── evaluation/
│       │   └── ...
│       │
│       └── experiments/
│           ├── runner.py
│           ├── corpus.py
│           ├── eval_corpus.py
│           ├── errors.py
│           └── __main__.py
│
├── data/
│   ├── raw/
│   │   └── eval/
│   │       └── *.html
│   │
│   └── processed/
│       └── eval_corpus.json
│
├── evaluation/
│   └── questions.json
│
├── experiments/
│   └── results/
│       ├── chunking-x-embedding-27.json
│       └── chunking-x-embedding-27.csv
│
├── tests/
│   ├── test_chunking.py
│   ├── test_embeddings.py
│   ├── test_embeddings_smoke.py
│   ├── test_retrieval.py
│   ├── test_mcp.py
│   ├── test_mcp_server.py
│   ├── test_synthesis.py
│   ├── test_citations.py
│   ├── test_orchestration.py
│   ├── test_experiment_runner.py
│   ├── test_eval_corpus.py
│   └── ...
│
├── DECISIONS.md
├── FLOW.md
├── PROJECT_STATE.md
├── pyproject.toml
└── README.md
```

---

# Getting Started

## Clone

```bash
git clone <repository-url>
cd uae-government-research-agent
```

## Create Virtual Environment

### Windows

```bash
python -m venv .venv
.venv\Scripts\activate
```

### Linux / macOS

```bash
python -m venv .venv
source .venv/bin/activate
```

## Install

```bash
pip install -e .
```

## Run Tests

```bash
python -m unittest discover -s tests -v
```

## Run the 27-Way Experiment

Ensure the three embedding models are available locally:

```text
sentence-transformers/all-MiniLM-L6-v2
intfloat/e5-base-v2
BAAI/bge-base-en-v1.5
```

Then run:

```bash
python -m uae_government_research_agent.experiments
```

---

# Research Methodology

The project follows a controlled experimental progression:

```text
Traditional RAG Baseline
        ↓
Chunking Comparison
        ↓
Embedding Comparison
        ↓
27-Way Controlled Experiment
        ↓
Retrieval Strategy
        ↓
Evidence Collection
        ↓
Evidence Sufficiency
        ↓
Agentic Research
        ↓
MCP v1 (official page / structured / calculation)
        ↓
Synthesis (collected evidence only)
        ↓
Citation Validation
        ↓
End-to-End Evidence-Aware RAG
```

Each stage is designed to answer a specific engineering question rather than adding components without measurement.

The central research question is:

> **How can an AI research system determine whether the evidence it retrieved is actually sufficient to support a reliable answer?**

---

# Evaluation Philosophy

The project treats retrieval as an experimentally measurable component rather than a black box.

A successful retrieval system should not only return semantically similar text.

It should return:

```text
Correct Source
      +
Correct Evidence
      +
Correct Ranking
      +
Sufficient Coverage
```

This is especially important for government research, where an answer may depend on a specific eligibility condition, exception, validity period, or procedural requirement.

---

# Limitations

The current benchmark has several deliberate limitations:

* The evaluation dataset contains 15 questions.
* The corpus currently contains 8 unique official documents.
* Retrieval evaluation is focused on the UAE visit-visa domain.
* The benchmark evaluates evidence retrieval rather than final answer generation.
* Semantic chunking currently uses a deterministic lexical boundary detector rather than an embedding-based boundary detector.
* Document-specific chunking currently supports HTML-oriented processing.
* Chunk size controls are currently character-based.
* FAISS currently uses exact inner-product search rather than approximate indexing.
* Retrieval reranking is not yet included in the benchmark.
* BM25/hybrid lexical retrieval is not yet included.
* MCP-based retrieval is implemented as a live path but is not part of the 27-way retrieval benchmark.
* Answer synthesis is implemented and gated by evidence sufficiency in `run_research`.
* Citation validation is lexical overlap, not an LLM judge.
* End-to-end RAG evaluation with answer-level metrics is separate from the current retrieval benchmark.

These limitations define the scope of the current experimental results and prevent the benchmark from being interpreted as a universal ranking of chunking or embedding models.

---

# Future Research

The retrieval benchmark provides the foundation for the next stage of the system:

### Retrieval Strategy

The current layer is deterministic. It compiles each planner evidence
requirement into a retrieval instruction. The measured default is vector
retrieval (`section` chunking, `BGE`, top-K=5). Requirements that need
live official information, structured values, or deterministic
calculation are routed to MCP v1. The layer does not use an LLM to
choose chunking or embedding.

Later work may still add:

* lexical retrieval
* additional official sources
* Streamable HTTP MCP hosting

### MCP v1

MCP is an additional retrieval option beside Vector RAG. Phase 1 tools:

* `retrieve_official_information` — current text from the allowlisted
  u.ae Visit Visa hub
* `extract_structured_values` — durations, amounts, and short visa
  category labels that appear in that page
* `compare_values` — arithmetic and comparison with no LLM

Those tools are also exposed by an official MCP FastMCP server over
**stdio**. Run:

```bash
python -m uae_government_research_agent.mcp.server
```

The research pipeline still calls `call_tool`. The server delegates to
the same function. MCP results become `RetrievedEvidence` hits and enter
Evidence Collection. Vector RAG is unchanged. The 27-way experiment was
not rerun.

### Evidence Collection

The current layer executes retrieval-strategy instructions and records
each hit as structured evidence: document ID, chunk ID, source URL,
title, retrieved text, score, rank, and the evidence requirement it
supports. Retrieved text is not rewritten.

Later collection across additional retrieval sources may also keep:

* access timestamps
* evidence spans
* source authority
* document identity

### Evidence Sufficiency

The current layer is deterministic. A research plan is sufficient only
when every evidence requirement is supported by associated collected
text. Retrieval scores are ignored, so unrelated high-similarity hits
do not count. Missing evidence is insufficient. The layer does not
generate an answer.

### Additional Research

If sufficiency is insufficient and lists missing requirements, the
system retrieves again using those requirement strings as queries,
merges the new evidence, and reassesses sufficiency. The loop is capped
at two rounds. It does not invent queries or generate an answer.

If still insufficient:

```text
Research
   ↓
Evaluate Evidence
   ↓
Insufficient
   ↓
Additional Research
   ↓
Evaluate Again
   ↓
Stop if still missing
```

### Synthesis

The current layer calls Groq through the existing HTTPX client and
writes a grounded answer from the supplied `EvidenceCollection` only.
It does not retrieve. Each statement must cite collected `chunk_id`
values. Those identifiers and source URLs are kept for citation
validation. Empty evidence, invalid JSON, unknown IDs, and failed LLM
calls raise `SynthesisError`.

The additional-research loop does not call synthesis. `run_research`
calls synthesis only when sufficiency is true.

### Citation Validation

Each synthesized statement must cite collected evidence identifiers.
Cited passage text must support the statement. Source URLs on the
answer must match those passages. Invalid citations are not published.

### End-to-End Orchestration

`run_research` connects planner → additional research → sufficiency
gate → synthesis → citation validation. Insufficient evidence does not
produce an answer.

### Conflict & Temporal Evidence

Government information can change over time or appear differently across official portals.

The research architecture therefore treats:

* source authority
* access time
* document version
* conflicting claims
* temporal validity

as first-class evidence attributes.

### End-to-End Evaluation

Once the evidence-aware research pipeline is complete, the system will be evaluated beyond retrieval metrics using answer-level evaluation, including groundedness, citation correctness, evidence coverage, and research efficiency.

---

# Engineering Principles

The project follows several core principles:

### Evidence over similarity

Semantic similarity is a retrieval mechanism, not proof.

### Measure before optimizing

Architecture choices are evaluated experimentally whenever practical.

### Preserve provenance

Official source URLs, document identity, and access time remain attached to retrieved evidence.

### Offline-first experimentation

Embedding and retrieval experiments are performed locally to minimize cost and improve reproducibility.

### Modular architecture

Chunking, embedding, vector storage, retrieval, evaluation, and agentic research are separated into independently testable components.

### Deterministic experiments

The same corpus, questions, K value, and evaluation methodology are used across configurations.

### Production-oriented research

The project is designed around engineering problems encountered in real research systems rather than a single demonstration query.

---

# Current System Status

The project currently provides a complete and reproducible **document ingestion → chunking → embedding → FAISS retrieval → evidence-aware evaluation** pipeline, plus deterministic **Retrieval Strategy**, **MCP v1** (in-process tools and an official stdio MCP server), **Evidence Collection**, **Evidence Sufficiency**, a bounded **Additional Research** loop, **Synthesis**, **Citation Validation**, and **end-to-end orchestration** (`run_research`).

The controlled 27-way experiment has established a measurable retrieval baseline across nine chunking strategies and three embedding models.

The strongest configuration on the current UAE government benchmark is:

```text
Section Chunking
        +
BAAI/bge-base-en-v1.5
        ↓
93.33% Hit@5
77.22% MRR
```

This retrieval benchmark forms the foundation for the next stage of the project: **answer-level evaluation** of published answers.

---

## Summary

This project explores how to build a reliable AI research system for government information.

Rather than treating RAG as:

```text
Retrieve → Generate
```

the system investigates:

```text
Plan
  ↓
Retrieve
  ↓
Collect Evidence
  ↓
Evaluate Sufficiency
  ↓
Research Again When Necessary
  ↓
Validate
  ↓
Answer with Evidence
```

The current experimental results demonstrate that retrieval quality is strongly influenced by both **document segmentation and embedding representation**, providing an empirical foundation for the evidence-aware research architecture that follows.

---

**Core Technologies:** Python · Sentence Transformers · FAISS · BeautifulSoup · RAG · Information Retrieval · Evidence-Aware AI · Agentic Research · Government Data · Retrieval Evaluation · Semantic Search

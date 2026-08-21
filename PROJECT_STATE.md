# Project state

Overwrite this file in place. It is the current truth, not a changelog.

**Last updated:** 2026-08-19

## Phase

**Phase 1 — UAE Visit Visa Information**

## Current stage

**Wednesday — Ingestion + Research Planner**

## What this project is

An evidence-aware AI research system for real UAE government information.
It is not a generic chatbot. Product flow is in `FLOW.md`. Technical
choices are in `DECISIONS.md`.

## Completed

- Repository bootstrap
- Official UAE source inspection
- HTTPX ingestion
- HTML parsing
- Clean document
- Metadata
- Raw source preservation
- Research Planner
- Groq integration
- Structured output validation
- Automated tests
- Successful live planner test

## Current source

One official page, configured in `ingestion/source.py`:

- **Name:** The Official Platform of the UAE Government
- **URL:** https://u.ae/en/information-and-services/visa-and-emirates-id/Types-of-visas/Visit-visa

This page is a listing/hub of visit-visa categories, not a complete
requirements document. Linked child pages have not been ingested.

## Current planner

Groq HTTP API via HTTPX. Live test used **GPT OSS 120B**
(`openai/gpt-oss-120b`) selected with `GROQ_MODEL`.
`GROQ_API_KEY` must be in the process environment; `.env` is not
auto-loaded.

## What exists

- Memory files: `DECISIONS.md`, `FLOW.md`, `PROJECT_STATE.md`, `README.md`
- Package `src/uae_government_research_agent/` with `ingestion/` and `planner/`
- Runtime dependency: HTTPX (`pyproject.toml`)
- Tests under `tests/` (`unittest`)
- `data/raw/` and `data/processed/` directories (raw HTML written when
  `ingest()` is given a `raw_dir`)

## What does not exist (intentionally)

- Chunking, embeddings, vector retrieval
- Retrieval evaluation, reranking, MCP
- Evidence evaluation, sufficiency loop, additional research
- Citation validation
- End-to-end answer generation
- API, UI, database, cloud deployment

## Known limitation

The selected Visit Visa URL is a hub page. Category links on that page
are not crawled.

## Next task

**Thursday — Chunking + Embeddings + Vector Retrieval + MCP
investigation/implementation where justified**

Those items are not implemented.

## Blockers

None for closing the Wednesday milestone. Live planner testing requires
`GROQ_API_KEY` (and a valid `GROQ_MODEL`) in the process environment.

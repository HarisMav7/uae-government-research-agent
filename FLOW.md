# Flow

This file describes how work and research currently move. The session
steps still apply. Implemented software flow is documented separately
from the target architecture.

## Session flow (contributors and agents)

1. Read `PROJECT_STATE.md` for what is true now.
2. Read `DECISIONS.md` before proposing structure, libraries, or modules.
3. Read this file for implemented flow and planned research flow.
4. Change only what the current task requires.
5. If a new module, dependency, or architecture piece is needed, record
   the decision in `DECISIONS.md` first.
6. Update `PROJECT_STATE.md` in place to match the new truth.

## Implemented ingestion flow

Phase 1 uses one configured official URL
(`ingestion/source.py`: UAE Visit Visa page on u.ae).

```
Source URL
        ↓
fetch_url()
        ↓
HTTPX
        ↓
Raw HTTP response
        ↓
preserve_raw()
        ↓
parse_html()
        ↓
CleanDocument
        ↓
Metadata
```

`ingest()` runs this sequence. Raw HTML bytes are stored separately from
clean text. Linked visa-category pages on the hub are not fetched.

## Implemented planner flow

```
Research Question
        ↓
create_plan()
        ↓
GroqPlannerClient
        ↓
Groq API
        ↓
JSON response
        ↓
JSON parsing
        ↓
ResearchPlan validation
        ↓
ResearchPlan
```

The planner does not fetch government pages, retrieve evidence, or answer
the question. Invalid or failed planning raises `PlanningError`; retrieval
must not proceed.

## Implemented retrieval strategy flow

```
ResearchPlan
        ↓
create_retrieval_plan()
        ↓
RetrievalPlan
  (one instruction per evidence requirement)
        ↓
execute_instruction() / execute_retrieval_plan()
        ↓
vector instruction → existing Retriever
mcp instruction    → MCP v1 tools
        ↓
RetrievedEvidence
```

The strategy layer is deterministic. It does not call Groq. Default
retrieval configuration is section chunking, BGE embeddings, and vector
top-K=5 from the 27-way experiment. Instructions may use `vector` or
`mcp`. MCP is selected for live official-page retrieval, structured
values, or deterministic comparison/calculation. The planner’s free-form
`retrieval_strategy` text is preserved and is not used to choose the
configuration.

## Implemented evidence collection flow

```
RetrievalPlan
        ↓
collect_evidence()
        ↓
execute_retrieval_plan()
        ↓
vector → existing Retriever
mcp    → MCP v1 tools
        ↓
RetrievedEvidence
        ↓
Evidence  (requirement + provenance + score/rank; MCP also keeps method + metadata)
        ↓
EvidenceCollection
```

Source text is copied from retrieved chunks or MCP tool content.
Collection does not rewrite passages or judge whether they are sufficient.

## Implemented MCP v1 flow

```
MCP instruction
        ↓
select_mcp_tool()
        ↓
retrieve_official_information
  | extract_structured_values
  | compare_values
        ↓
allowlisted u.ae Visit Visa fetch (HTTPX + existing HTML parser)
  or deterministic calculation
        ↓
McpToolResult (URL, title, timestamp, content, metadata, calculation)
        ↓
to_retrieved_evidence()
        ↓
Evidence Collection
```

MCP v1 does not call an LLM. It does not invent government APIs. Phase 1
retrieves only the existing Visit Visa hub.

## Implemented MCP protocol server

```
MCP host / in-memory test client
        ↓
Model Context Protocol (stdio, or in-memory session in tests)
        ↓
FastMCP server (`create_mcp_server`)
        ↓
call_tool()   ← same in-process tools as retrieval
        ↓
JSON payload (URL, title, timestamp, content, metadata, calculation)
        ↓
payload_to_tool_result() → to_retrieved_evidence()
        ↓
Evidence Collection
```

Run the stdio server with:

```
python -m uae_government_research_agent.mcp.server
```

The research loop still calls `execute_mcp_instruction` → `call_tool`
directly. The protocol server is the MCP-facing adapter over that
implementation.

## Implemented evidence sufficiency flow

```
ResearchPlan + EvidenceCollection
        ↓
assess_sufficiency()
        ↓
SufficiencyResult
  sufficient
  satisfied / unsatisfied requirements
  missing requirements
  supporting evidence IDs
  reason
```

Sufficiency is conservative and deterministic. Retrieval scores are not
used. Unrelated collected text does not satisfy a requirement. No answer
is generated.

## Implemented additional research flow

```
ResearchPlan
        ↓
create_retrieval_plan() + collect_evidence()
        ↓
assess_sufficiency()
        ↓
sufficient? ── YES → ResearchRun (1 round)
        │
        NO, missing requirements, rounds < max
        ↓
create_retrieval_plan(missing requirements only)
        ↓
collect_evidence()
        ↓
merge with previous evidence
        ↓
assess_sufficiency()
        ↓
stop at sufficient, nothing missing, or max_rounds=2
```

Follow-up queries are the missing requirement strings. Previously
collected evidence is kept. The loop does not call Groq.

## Implemented synthesis flow

```
ResearchPlan + EvidenceCollection
        ↓
synthesize_answer()
        ↓
Groq via HTTPX (existing GroqPlannerClient)
        ↓
JSON (answer + statements with evidence_ids)
        ↓
validate IDs against collected chunk_id values
        ↓
SynthesizedAnswer
  answer
  statements
  cited_evidence_ids
  cited_source_urls
```

Synthesis does not retrieve. Empty collections, invalid model output,
unknown evidence IDs, and failed LLM calls raise `SynthesisError`.
`conduct_research` does not call synthesis. `run_research` calls it
only after sufficiency is true.

## Implemented citation validation flow

```
SynthesizedAnswer + EvidenceCollection
        ↓
validate_citations()
        ↓
CitationValidationResult
  valid
  issues
  unknown_evidence_ids
  reason
```

Each statement’s `evidence_ids` must exist in the collection. Cited
text must support the statement. Source URLs must match. No LLM.

## Implemented end-to-end flow

```
research question (optional) or ResearchPlan
        ↓
create_plan() if question
        ↓
conduct_research()
        ↓
sufficient? ── NO → unpublished ResearchOutcome (no synthesis)
        │
        YES
        ↓
synthesize_answer()
        ↓
validate_citations()
        ↓
valid? ── NO → unpublished ResearchOutcome (draft kept)
        │
        YES
        ↓
published ResearchOutcome (answer + cited IDs/URLs)
```

Ingestion through citation validation and `run_research` are
implemented. Answer-level evaluation on the 15-question set is not.

## Target research flow

```
Research Question
        ↓
Research Planner              ← implemented
        ↓
Evidence Requirements
        ↓
Retrieval Strategy            ← implemented
        ↓
Retrieval                     ← implemented (vector + MCP v1 + MCP stdio server)
        ↓
Evidence Collection           ← implemented
        ↓
Evidence Evaluation           ← implemented (sufficiency)
        ↓
Sufficient?
├── YES → Synthesis           ← implemented (gated by run_research)
└── NO  → Additional Research ← implemented (bounded)
        ↓
Citation Validation           ← implemented
        ↓
Published answer
```

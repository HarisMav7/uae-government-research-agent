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

Ingestion and planning are separate implemented paths. They are not yet
wired into an end-to-end answer pipeline.

## Future / planned research flow

Not currently implemented.

```
Research Question
        ↓
Research Planner
        ↓
Evidence Requirements
        ↓
Retrieval Strategy
        ↓
Retrieval
        ↓
Evidence Collection
        ↓
Evidence Evaluation
        ↓
Sufficient?
├── YES → Synthesis
└── NO  → Additional Research
        ↓
Citation Validation
        ↓
Answer
```

This target sequence remains a hypothesis. Later implementation must still
prefer official UAE government sources and keep citations checkable.

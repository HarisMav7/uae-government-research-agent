# Flow

This file describes intended process, not implemented software. Nothing
here is a license to add modules or libraries.

## Session flow (contributors and agents)

1. Read `PROJECT_STATE.md` for what is true now.
2. Read `DECISIONS.md` before proposing structure, libraries, or modules.
3. Read this file for the intended research process.
4. Change only what the current task requires.
5. If a new module, dependency, or architecture piece is needed, record
   the decision in `DECISIONS.md` first.
6. Update `PROJECT_STATE.md` in place to match the new truth.

## Research flow (product intent)

The agent’s job is to answer questions using UAE government sources, with
traceable evidence. Until implementation is justified, treat the following
as the target process—not as a system design.

1. **Intake** — Receive a research question and any constraints (scope,
   time window, language, audience).
2. **Clarify** — Identify what would make the answer complete, and what
   is out of scope. Do not invent policy.
3. **Source identification** — Prefer official UAE government
   publications and sites. Record candidate sources before collecting.
4. **Collection** — Gather primary material. Keep the source identity
   with every excerpt (publisher, title, URL or document id, date
   accessed, relevant section).
5. **Verification** — Check that claims are supported by the collected
   material. Flag gaps, conflicts, and unofficial restatements.
6. **Synthesis** — Answer the question in the requester’s terms. Separate
   sourced fact from inference. Cite sources next to claims.
7. **Delivery** — Produce a reviewable result: answer, citations, open
   questions, and limitations.

Later implementation must preserve this sequence. It must not skip
citation or treat unofficial summaries as equivalent to primary
government sources.

## What this flow does not decide

- How sources are fetched (browser, HTTP, bulk download, manual ingest)
- How documents are stored
- How models or tools are invoked
- Whether the interface is CLI, API, or something else
- Evaluation, deployment, or hosting

Those remain open until a requirement in `DECISIONS.md` selects them.

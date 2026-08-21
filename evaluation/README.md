# UAE visit-visa retrieval evaluation set

Offline evaluation questions and official ground-truth locators for the
UAE Government Evidence-Aware Research Agent.

This set is **independent of the 27-way experiment**
(9 chunking strategies × 3 embedding models). Every configuration must
use the same questions and the same ground truth.

## What this is

A small, high-quality retrieval evaluation dataset built from **real**
official UAE government pages that were fetched and inspected (accessed
2026-08-21).

Ground truth is **verbatim evidence** from those pages. It was not
written by an LLM and was not taken from blogs, Medium, travel agencies,
or unofficial visa sites.

The dataset does **not** contain model answers for end-to-end generation.
It identifies which official page and section a retriever should surface.

## Files

- `questions.json` — 15 questions with source URL, title, section, and
  evidence locators

## Official sources used

| Publisher | Pages used |
| --- | --- |
| The Official Platform of the UAE Government (`u.ae`) | Check if you need a visa; Jobseeker visit visa; Tourist visa (including 5-year and GCC-resident notes); Visit visa to explore investment opportunities; Residence visa for studying in the UAE |
| GDRFA Dubai (`gdrfad.gov.ae`) | Single-entry tourist visa; Multi-entry tourist visa (5 years); Visit visa for a relative or friend (one entry) |

ICP is cited **on** the official `u.ae` tourist-visa page (5-year visa
and GCC-resident eVisa notes). A standalone ICP HTML service page was not
required for these locators.

## Question coverage

| ID | Pattern |
| --- | --- |
| Q01 | Direct factual (GCC citizens) |
| Q02 | Document requirements (jobseeker) |
| Q03 | Passport validity |
| Q04 | Sponsor / who may issue a tourist visa |
| Q05 | Nationality-specific identity card |
| Q06 | Tourist visa |
| Q07 | Relative/friend visit visa |
| Q08 | GCC resident eVisa |
| Q09 | 5-year tourist visa stay |
| Q10 | Study in the UAE (official student **residence** visa page) |
| Q11 | Investment/business visit visa |
| Q12 | Multi-part (5-year documents + stay limits) |
| Q13 | Conditional/special case (foreign wife of a GCC citizen) |
| Q14 | Jobseeker visa, no host/sponsor |
| Q15 | Multi-part (investment eligibility + documents) |

## How later experiments must use this set

1. Keep `questions.json` unchanged across all 27 configurations.
2. For each question, retrieve top-K chunks from the indexed official
   sources.
3. Score whether retrieved chunks contain the `evidence_locator.quote`
   (or equivalent text from the same `relevant_section` on `source_url`).
4. Do not swap in unofficial pages as substitutes for a miss.

## Limitations

- The original Visit Visa hub on `u.ae` is a listing page; category
  pages and GDRFA service pages supply the evidence.
- The dedicated `u.ae` URLs `/visit-visas` and `/evisa-for-gcc-residents`
  returned HTTP 404 at access time. GCC-resident eVisa text was taken
  from the official Tourist visa page, which includes that section.
- Q10 uses the official **student residence visa** page. A separate
  “study/training visit visa” service page was not retrieved as a 200
  HTML document.
- GDRFA `node/2091` (“How do I apply for a visit visa?”) returned HTTP
  403 and is **not** in this set.
- Fees and conditions on GDRFA pages can change; locators are tied to
  the accessed page snapshot date in `questions.json`.

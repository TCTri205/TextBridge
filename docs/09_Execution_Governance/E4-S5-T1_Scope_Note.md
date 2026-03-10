# E4-S5-T1 Scope Note - Canonical Anchor Generation and Text Normalization

## Context

- Issue: `TextBridge-urf.5.5.1` (`E4-S5-T1`)
- Story: `E4-S5` - Canonical anchor generation `[Text]{#block_id}` + text normalization
- Sprint: `S4`
- Gate/Risk: `Mapping integrity`

## Scope Lock

### In Scope

1. Define the subtask boundary and contract baseline for canonical anchor generation and text normalization before implementation.
2. Produce an implementation plan for downstream subtask `E4-S5-T2`.
3. Map acceptance criteria, gate intent, verification expectations, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No runtime implementation changes to anchor parsing, validator execution, or text normalization logic in this subtask.
2. No edits to unrelated API contracts, frontend flows, or governance thresholds outside story `E4-S5`.
3. No benchmark tuning, dataset expansion, or release-score policy changes.
4. No changes to stories outside the Stage 2 mapping/normalization boundary.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E4-S5-T1`.

## Required Output 2: Implementation Plan (for `E4-S5-T2`)

1. Implement canonical anchor generation that emits exactly one markdown anchor per normalized `TEXT` block using the required `[Text]{#block_id}` format.
2. Define and apply a deterministic text-normalization envelope for Unicode/encoding/whitespace/line-break handling, bounded to Latin, Vietnamese diacritics, and basic horizontal CJK support promised by MVP docs.
3. Enforce 1:1 mapping validation between normalized `TEXT` blocks and parsed anchors, with stable grouping/report ordering for `missingAnchors`, `duplicateAnchors`, and `orphanAnchors` by `block_id asc`.
4. Keep anchor and normalization semantics traceable to the versioned deterministic pipeline contract so future identity-affecting changes require explicit regression review.
5. Add focused validator and normalization tests covering valid anchors, malformed/duplicate/orphan cases, and normalization edge cases for Unicode/whitespace/line-break inputs within the MVP envelope.
6. Prepare downstream evidence for `E4-S5-T2`: touched implementation paths, validator test output, normalization assumptions, and any manifest/policy-version implications relevant to `G-07` preparation.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E4-S5` acceptance criteria, gate/risk (`Mapping integrity`), and story evidence target (`Anchor validator suite`). |
| Story-level execution contract for this subtask | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Defines the S4-S8 source-map rules, read-budget discipline, AC-to-read coverage requirement, and subtask metadata contract. |
| Canonical anchor generation, validator behavior, deterministic ordering, and normalization-related adapter errors | `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` | Canonical Stage 2 specification for `[Text]{#block_id}`, 1:1 anchor mapping, validator ordering by `block_id`, deterministic tie-breaks, and `ERROR_ANCHOR_NORMALIZATION_FAILED`. |
| Pipeline-level mapping-integrity and determinism principles | `docs/05_AI_Engines/Pipelines.md` | Defines mapping integrity as a mandatory release gate and requires semantic traceability through versioned deterministic pipeline decisions. |
| Gate pass/fail evidence style for mapping/determinism work | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md`; `docs/08_Testing_QA/Quality_Assurance.md` | Defines gate policy for determinism/mapping evidence and the canonical anchor validator + determinism suites that downstream implementation must satisfy. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E4-S5-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: Files outside story scope, unrelated contracts, unrelated runtime/QA governance artifacts

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] Acceptance criteria, gate intent, and evidence expectations map to authoritative required reads.
- [x] Implementation plan is bounded to downstream subtask `E4-S5-T2`.
- [x] No-touch boundary is preserved for unrelated files outside story `E4-S5`.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E4-S5-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

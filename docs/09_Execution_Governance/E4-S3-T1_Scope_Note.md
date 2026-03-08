# E4-S3-T1 Scope Note - Line Clustering/Paragraph Grouping/Reading-Order Baseline

## Context

- Issue: `TextBridge-urf.5.3.1` (`E4-S3-T1`)
- Story: `E4-S3` - Line clustering + paragraph grouping + reading-order by domain
- Sprint: `S4`
- Gate/Risk: `Mapping quality`

## Scope Lock

### In Scope

1. Define subtask boundary and contract baseline for `E4-S3` before implementation.
2. Produce implementation plan for downstream subtask `E4-S3-T2`.
3. Map acceptance criteria, gate intent, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No production algorithm implementation changes in this subtask.
2. No OpenAPI or contract narrative changes for unrelated stories.
3. No benchmark tuning or release-threshold edits.
4. No fixture regeneration outside what is needed to define implementation scope.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E4-S3-T1`.

## Required Output 2: Implementation Plan (for E4-S3-T2)

1. Implement deterministic line clustering for `TEXT` blocks using canonical thresholds: UI `abs(centerY delta) <= 0.35 * h_med`, MANGA `<= 0.40 * h_med`, and `vertical_overlap_ratio >= 0.45`.
2. Implement paragraph grouping policy with canonical gap/alignment constraints tied to `h_med`, with domain-aware behavior for UI vs MANGA.
3. Implement reading-order resolution by domain, including engine-order usage conditions and deterministic fallback ordering for MANGA when confidence is below threshold.
4. Enforce deterministic tie-break ordering by `block_id asc` in all sort phases where ties can occur.
5. Add focused unit/fixture tests to prove clustering/grouping/ordering stability and cross-run determinism for the same normalized input.
6. Prepare evidence artifacts for `E4-S3-T3` verification, including fixture report and command outputs.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E4-S3` objective, acceptance criteria thresholds, gate intent, and evidence direction. |
| Story-level source-map execution contract | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical mapping source for required reads/outputs/verification/no-touch discipline. |
| Line clustering, paragraph grouping, and reading-order deterministic rules | `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` | Canonical stage-2 algorithm spec for thresholds, deterministic order, and validator behavior. |
| Pipeline-level reliability and determinism principles | `docs/05_AI_Engines/Pipelines.md` | Defines MVP reliability model and deterministic business semantics expectations. |
| Gate pass/fail policy and evidence style | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines gate evidence and no-silent-regression policy used by downstream verification. |

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC/gate intent mapped to authoritative required reads.
- [x] Implementation plan is bounded to `E4-S3-T2` scope.
- [x] No-touch boundary preserved for unrelated contract/governance files.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E4-S3-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

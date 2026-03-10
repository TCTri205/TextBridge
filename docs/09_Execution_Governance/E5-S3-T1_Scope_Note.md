# E5-S3-T1 Scope Note - Fit Policy and Overflow Semantics Baseline

## Context

- Issue: `TextBridge-urf.6.3.1` (`E5-S3-T1`)
- Story: `E5-S3` - Fit policy + overflow semantics
- Sprint: `S5`
- Gate/Risk: `G-07 prep`

## Scope Lock

### In Scope

1. Define the subtask boundary and contract baseline for Stage 4 fit policy and overflow warning/error semantics before implementation.
2. Produce an implementation plan for downstream subtask `E5-S3-T2`.
3. Map acceptance criteria, gate intent, verification expectations, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No runtime implementation changes to Stage 3 fallback behavior, cache policy, or memory-pressure controls in this subtask.
2. No edits to benchmark thresholds, release-gate policy, or unrelated API/frontend/governance artifacts outside story `E5-S3`.
3. No expansion into incremental recompute, manifest audit, or workspace quota work reserved for `E5-S4`, `E5-S5`, and `E5-S6`.
4. No contract-surface broadening beyond locking the warning/error semantics and implementation boundary needed for `E5-S3`.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E5-S3-T1`.

## Required Output 2: Implementation Plan (for `E5-S3-T2`)

1. Implement the canonical Stage 4 fit-policy sequence so render attempts preserve the original font size first, then wrap to polygon bounds, then shrink font size only within the allowed policy envelope before declaring overflow.
2. Keep overflow handling aligned to the canonical contract: emit `WARN_OVERFLOW_UNRESOLVED` when rendering completes but unresolved overflow remains, and emit `ERROR_RENDER_OVERFLOW` when rendering cannot continue safely.
3. Bound `E5-S3` implementation to Stage 4 text-fit and overflow decision logic only; do not change Stage 3 fallback ordering, Stage 4 cache strategy, or broader release-governance thresholds.
4. Add focused overflow fixtures that cover successful wrap/shrink cases, warning-only completion cases, and hard-error termination cases for the same Stage 4 policy path.
5. Capture downstream evidence for `E5-S3-T2`: touched implementation paths, overflow-fixture results, and any deterministic-semantic assumptions that must remain stable for `G-07` preparation.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E5-S3` objective, acceptance criterion (`WARN_OVERFLOW_UNRESOLVED` and `ERROR_RENDER_OVERFLOW` must follow contract), gate/risk (`G-07 prep`), and evidence target (`Overflow fixtures`). |
| Story-level execution contract for this subtask | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source for S4-S8 execution rules, required-read discipline, subtask metadata, and AC-to-read coverage expectations. |
| Canonical Stage 4 fit-policy and overflow semantics | `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` | Defines the Stage 4 fit-policy order (keep font size, wrap, shrink) and the canonical warning/error split between `WARN_OVERFLOW_UNRESOLVED` and `ERROR_RENDER_OVERFLOW`. |
| MVP hardening boundary for render correctness over scope expansion | `docs/02_Architecture/MVP_Hardening_Decisions.md` | Establishes that MVP hardening must prioritize deterministic semantic correctness and release safety without expanding into post-MVP fidelity or unrelated reliability work. |
| Gate-evidence discipline for `G-07` prep and deterministic verification posture | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md`; `docs/08_Testing_QA/Quality_Assurance.md` | Define evidence expectations for determinism-oriented validation and identify overflow fixtures as part of the semantic safety verification posture. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E5-S3-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: Files outside story scope, unrelated Stage 3 fallback stories, unrelated cache/manifest stories, unrelated API/frontend/governance artifacts

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] Acceptance criteria, gate intent, and done evidence map to authoritative required reads.
- [x] Implementation plan is bounded to downstream subtask `E5-S3-T2`.
- [x] No-touch boundary is preserved for unrelated files outside story `E5-S3`.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E5-S3-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

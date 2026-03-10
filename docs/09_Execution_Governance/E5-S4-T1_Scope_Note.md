# E5-S4-T1 Scope Note - Incremental Recompute and Neighborhood Invalidation Baseline

## Context

- Issue: `TextBridge-urf.6.4.1` (`E5-S4-T1`)
- Story: `E5-S4` - Incremental recompute block-level + neighborhood invalidation
- Sprint: `S5`
- Gate/Risk: `Performance safety`

## Scope Lock

### In Scope

1. Define the subtask boundary and contract baseline for block-level incremental recompute and deterministic neighborhood invalidation before implementation.
2. Produce an implementation plan for downstream subtask `E5-S4-T2`.
3. Map acceptance criteria, gate intent, verification expectations, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No runtime implementation changes to Stage 3 or Stage 4 execution in this subtask.
2. No edits to cache TTL policy, workspace quota/isolation guard behavior, or manifest-writer integrity checks that belong to `E5-S5` and `E5-S6`.
3. No benchmark-threshold retuning, queue-budget changes, or release-gate policy updates outside what is needed to lock the `E5-S4` contract baseline.
4. No changes to unrelated API, frontend, or governance artifacts outside story `E5-S4`.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E5-S4-T1`.

## Required Output 2: Implementation Plan (for `E5-S4-T2`)

1. Implement block-level incremental recompute so small edits rerun only the edited block and deterministic neighbors instead of a full-page render path.
2. Apply the canonical neighborhood invalidation rule using same-page `TEXT` neighbors and `overlap_ratio_n = area(polygon_new_edited_block intersect polygon_n) / area(polygon_n)`, invalidating neighbors only when `overlap_ratio_n > 0.15`.
3. Record invalidate reasons with the required deterministic priority `SELF_EDIT -> NEIGHBOR_OVERLAP -> POLICY_VERSION_MISMATCH`, and sort invalidated blocks by `block_id asc` before execution.
4. Keep the implementation boundary focused on recompute/invalidation mechanics needed for `E5-S4`; do not expand into cache TTL/quota policy or manifest-audit work reserved for downstream stories.
5. Add focused performance-safety tests that prove a small edit does not trigger full-page rerun, covers neighbor-overlap boundary cases, and preserves stable invalidation ordering.
6. Prepare downstream evidence for `E5-S4-T2`: touched implementation paths, incremental recompute test output, and assumptions/dependencies needed before `E5-S6` manifest-audit sequencing begins.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E5-S4` objective, acceptance criteria (`Edit nho khong rerun full page`), gate/risk (`Performance safety`), evidence target (`Incremental recompute tests`), and sequencing relevance before `E5-S6`. |
| Story-level execution contract for this subtask | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source for S4-S8 execution rules, required-read budget, mandatory subtask metadata, and AC-to-read coverage expectations. |
| Canonical incremental recompute and neighborhood invalidation policy | `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` | Defines block-level incremental recompute, canonical cache/invalidation key shape, neighbor-overlap formula and threshold, invalidate-reason priority, and required `block_id asc` ordering. |
| MVP hardening boundary for deterministic performance-safe behavior | `docs/02_Architecture/MVP_Hardening_Decisions.md` | Establishes that MVP hardening must prioritize deterministic semantic correctness, release-safe reliability, and drift control over broader scope expansion. |
| Verification and gate-evidence posture for performance safety | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines gate evidence discipline, pass/fail expectations, and the rule that performance-safety validation must rely on concrete evidence instead of threshold exceptions or undocumented retries. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E5-S4-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: Files outside story scope, unrelated cache-policy stories (`E5-S5`), unrelated manifest-integrity stories (`E5-S6`), unrelated API/FE/governance artifacts

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] Acceptance criteria, gate intent, and done evidence map to authoritative required reads.
- [x] Implementation plan is bounded to downstream subtask `E5-S4-T2`.
- [x] No-touch boundary is preserved for unrelated files outside story `E5-S4`.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E5-S4-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

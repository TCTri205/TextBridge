# E5-S2-T1 Scope Note - Deterministic Fallback Chain and Seam Check Baseline

## Context

- Issue: `TextBridge-urf.6.2.1` (`E5-S2-T1`)
- Story: `E5-S2` - Deterministic fallback chain `TELEA -> NS -> SOLID_PATCH` + seam checks
- Sprint: `S4`
- Gate/Risk: `Determinism/render resilience`

## Scope Lock

### In Scope

1. Define the subtask boundary and contract baseline for Stage 3 deterministic fallback selection, seam checks, and policy-version traceability before implementation.
2. Produce an implementation plan for downstream subtask `E5-S2-T2`.
3. Map acceptance criteria, gate intent, verification expectations, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No runtime implementation changes in this subtask; `E5-S2-T1` is limited to scope and contract alignment.
2. No edits to Stage 3 dilation, measurement-ring construction, or complexity-score formula already locked by `E5-S1`.
3. No expansion into Stage 4 fit policy, overflow semantics, incremental recompute, manifest audit, memory-pressure controls, or unrelated release-governance thresholds.
4. No changes to unrelated API, frontend, or governance artifacts outside story `E5-S2`.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E5-S2-T1`.

## Required Output 2: Implementation Plan (for `E5-S2-T2`)

1. Implement the canonical Stage 3 fallback decision tree exactly as documented: low-complexity blocks remain on `INPAINT_TELEA`, mid-band blocks may progress `INPAINT_TELEA -> INPAINT_NS -> SOLID_PATCH`, and high-complexity blocks start with `INPAINT_NS` before degrading to `SOLID_PATCH` when seam checks fail.
2. Preserve the canonical threshold contract from the story acceptance criteria and pipeline spec: `0.35/0.65` complexity cut points, `+-0.02` conservative fast-path boundary handling, and no reordering of the allowed fallback path for any branch.
3. Run seam validation after every `INPAINT_TELEA` or `INPAINT_NS` attempt using the canonical seam formula and fail threshold `seam_score > 0.22` before accepting block output.
4. Keep radius selection aligned to the Stage 3 `d`-based policy from `E5-S1`, and preserve `inpaintPolicyVersion` governance whenever seam, radius, threshold, ROI/ring, or stage-budget guard semantics change.
5. Add focused deterministic fixtures for all three complexity bands, seam-fail transitions, and the latency-protection path that may push remaining blocks to `SOLID_PATCH` when Stage 3 exceeds `0.8 * stage3_budget_ms`.
6. Capture downstream evidence for `E5-S2-T2`: touched implementation paths, deterministic render fixture output, and any policy-version assumptions needed before `E5-S3` and `E8-S2/E8-S3` consume this behavior.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E5-S2` objective, acceptance criteria for canonical thresholds/order, story dependency on `E5-S1`, gate/risk posture, and downstream evidence expectations. |
| Story-level execution contract for this subtask | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source for required-read discipline, subtask metadata contract, S4-S8 execution rules, and AC-to-read coverage expectations. |
| Canonical Stage 3 fallback ordering, thresholds, seam checks, budget guard, and policy-version rule | `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` | Defines the deterministic fallback branches, complexity thresholds, seam-score formula/threshold, `d`-mapped radii, Stage 3 budget guard, and `inpaintPolicyVersion` bump conditions. |
| MVP hardening boundary for semantic determinism over visual-fidelity expansion | `docs/02_Architecture/MVP_Hardening_Decisions.md` | Establishes that MVP uses deterministic classical-CV fallback behavior and semantic correctness instead of deep-inpaint default or broader fidelity expansion. |
| Gate interpretation for determinism evidence and release-blocker posture | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines `G-07` determinism semantic expectations, evidence style, and the hard-blocker policy that prevents threshold/order drift from being waived. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E5-S2-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: Files outside story scope, unrelated runtime paths, unrelated Stage 4/Stage 5 stories, unrelated API/frontend/governance artifacts

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] Acceptance criteria, gate intent, and done evidence map to authoritative required reads.
- [x] Implementation plan is bounded to downstream subtask `E5-S2-T2`.
- [x] No-touch boundary is preserved for unrelated files outside story `E5-S2`.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E5-S2-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

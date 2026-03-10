# E5-S1-T1 Scope Note - Adaptive Mask Dilation and Measurement Ring Baseline

## Context

- Issue: `TextBridge-urf.6.1.1` (`E5-S1-T1`)
- Story: `E5-S1` - Adaptive mask dilation + measurement ring + complexity scoring
- Sprint: `S4`
- Gate/Risk: `Render safety`

## Scope Lock

### In Scope

1. Define the subtask boundary and contract baseline for adaptive mask dilation, measurement-ring construction, and complexity scoring before implementation.
2. Produce an implementation plan for downstream subtask `E5-S1-T2`.
3. Map acceptance criteria, gate intent, verification expectations, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No runtime implementation changes to Stage 3 inpaint/fallback behavior in this subtask.
2. No edits to fallback-chain thresholds, seam-score thresholds, render overflow semantics, or memory-pressure policy outside what is needed to define the `E5-S1` baseline.
3. No changes to unrelated API, frontend, launch, or governance documents outside story `E5-S1`.
4. No benchmark retuning, golden-set expansion, or release-threshold changes.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E5-S1-T1`.

## Required Output 2: Implementation Plan (for `E5-S1-T2`)

1. Implement the canonical adaptive dilation policy for Stage 3 using `d = clamp(round(0.06 * s), 3, 8)` with the required confidence/stroke-hint adjustment and `MORPH_ELLIPSE` kernel.
2. Build `measurement_ring` exactly as `dilate(polygon_mask, roi_outer_margin_px) - dilate(polygon_mask, d)` with `roi_outer_margin_px = max(d, 6)` so all complexity sub-metrics are measured on the same ring.
3. Compute `edge_density`, `local_variance`, and `color_entropy` from the shared measurement ring and combine them into a normalized `complexity` score in `[0,1]`.
4. Keep the Stage 3 baseline scoped to `E5-S1`: define telemetry-safe outputs and policy-version traceability without changing fallback ordering reserved for `E5-S2`.
5. Add focused render-safety tests covering dilation bounds, kernel choice, measurement-ring construction, complexity normalization, and threshold-boundary fixtures that feed downstream fallback behavior.
6. Prepare downstream evidence for `E5-S1-T2`: touched implementation paths, render-safety test output, and any policy-version assumptions needed before `E5-S2` fallback-chain work begins.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E5-S1` objective, acceptance criteria, gate/risk (`Render safety`), dependency on downstream work, and story-level evidence target (`Render safety suite`). |
| Subtask execution contract for S4-S8 stories | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source for required-read discipline, subtask metadata contract, read-budget rules, and AC-to-read coverage expectations. |
| Canonical Stage 3 dilation, ROI ring, and complexity-score policy | `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` | Defines the adaptive dilation formula, `MORPH_ELLIPSE` kernel, `measurement_ring` geometry, score formula, and normalized `[0,1]` complexity contract. |
| MVP hardening intent for deterministic render safety over visual fidelity | `docs/02_Architecture/MVP_Hardening_Decisions.md` | States Stage 3 hardening must prioritize semantic correctness and deterministic fallback/reliability behavior for MVP. |
| Verification and evidence expectations for render safety | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md`; `docs/08_Testing_QA/Quality_Assurance.md` | Define gate evidence style and the render-safety suite expectations for adaptive dilation, measurement-ring consistency, warning/error semantics, and escalation behavior. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E5-S1-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: Files outside story scope, unrelated contracts, unrelated runtime/QA governance artifacts

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] Acceptance criteria, gate intent, and done evidence map to authoritative required reads.
- [x] Implementation plan is bounded to downstream subtask `E5-S1-T2`.
- [x] No-touch boundary is preserved for unrelated files outside story `E5-S1`.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E5-S1-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

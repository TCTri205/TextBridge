# E8-S2-T1 Scope Note - Full Tier-1 Suite Contract Baseline

## Context

- Issue: `TextBridge-urf.9.2.1` (`E8-S2-T1`)
- Story: `E8-S2` - Full Tier-1 suites execution (anchor/adapter/render/determinism/race/lease/idempotency/snapshot conflict/memory)
- Sprint: `S7`
- Gate/Risk: `G-07/G-10`

## Scope Lock

### In Scope

1. Define the subtask boundary and contract baseline for `E8-S2` before Tier-1 implementation and evidence work start.
2. Produce an implementation plan for downstream subtask `E8-S2-T2`.
3. Map acceptance criteria, gate intent, verification expectations, and done evidence to authoritative documents.
4. Lock the story boundary between Tier-1 semantic safety execution (`E8-S2`) and later benchmark/capacity work (`E8-S3`/`E8-S4`).

### Out of Scope (Non-goals)

1. No runtime implementation changes to API handlers, workers, frontend flows, queue orchestration, or deployment infrastructure in this subtask.
2. No execution of the full Tier-1 suite, RC benchmark runs, soak tests, or release-signoff evidence generation in this subtask.
3. No retuning of gate thresholds, memory envelopes, determinism criteria, or benchmark workload policy outside the already published QA and governance documents.
4. No broad backlog reshaping, no closure of downstream release stories, and no edits outside story-owned QA/governance scope unless required to link evidence.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E8-S2-T1`.

## Required Output 2: Implementation Plan (for `E8-S2-T2`)

1. Build or finalize the story-owned Tier-1 execution substrate for `E8-S2`: commands, harness glue, and evidence paths needed to run anchor, adapter, render, determinism, race/lease/idempotency, snapshot conflict, and memory-pressure suites as one coherent release-blocker package.
2. Keep the implementation surface narrow to QA/governance artifacts, focused scripts, test harness wiring, and story-scoped evidence outputs; do not fold in unrelated runtime feature work that belongs to earlier dependency stories.
3. Encode the canonical release boundary for downstream implementation: `E8-S2` proves Tier-1 semantic safety and memory-safety execution on the approved QA baseline, while throughput, queue-envelope, and `>= 200` page RC capacity validation remain `E8-S3`.
4. Carry forward the cross-story sequencing constraint from the implementation plan: final Tier-1 closure for `E8-S2` must cite manifest-audit evidence produced by `E5-S6`, including artifact id, commit SHA, and runtime profile, rather than inventing a separate dependency path.
5. Prepare downstream evidence inputs for `E8-S2-T2`: suite inventory, required artifact locations, prerequisite story evidence references (`E3-S4`, `E4-S4`, `E5-S2`, `E5-S6`, `E5-S7`, `E6-S2`), and any assumptions that `E8-S2-T3/T4` must preserve.
6. Add focused verification support so later evidence work can prove `determinism_regression_count = 0`, memory/OOM safety, and lifecycle-safe race handling without redefining the story contract.

## Canonical QA Boundary

1. `E8-S2` owns full Tier-1 release-blocker execution across anchor, adapter, render, determinism, race/lease/idempotency, snapshot conflict, and memory pressure.
2. `E8-S2` is a semantic-safety and memory-safety story tied to `G-07/G-10`; it is not the benchmark/capacity story for `G-08/G-09`.
3. Full Tier-1 execution must run on the approved QA baseline and preserve deterministic manifest linkage, but RC capacity sufficiency (`>= 200` pages, throughput, queue envelope) is explicitly deferred to `E8-S3`.
4. Downstream evidence must remain traceable to authoritative upstream implementation stories rather than restating runtime contracts inside QA artifacts.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E8-S2` objective, acceptance criterion (`determinism_regression_count = 0`), gate linkage (`G-07/G-10`), story sequencing, and evidence target (`Tier-1 report`). |
| Story-level subtask contract, read-budget discipline, and closure requirements for T1 work | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Defines the S4-S8 execution contract, anti-overread rules, and the requirement that every AC/gate/evidence claim map to required reads. |
| Tier-1 suite scope, release-blocker semantics, and checklist expectations for determinism/race/memory coverage | `docs/08_Testing_QA/Quality_Assurance.md` | Canonical QA source for Tier-1 composition, deterministic-manifest expectations, race/lease/idempotency coverage, snapshot-conflict verification, and memory/OOM safety requirements. |
| Gate discipline and hard-blocker interpretation for `G-07` and `G-10` | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines pass/fail thresholds, hard-blocker handling, evidence discipline, and sign-off expectations for release-gate claims. |
| 8GB profile and memory/capacity boundary that `E8-S2` must respect without over-claiming capacity readiness | `docs/09_Execution_Governance/Performance_and_Capacity_Baseline_8GB.md` | Defines the baseline environment, memory envelope, and the separation between story-scoped Tier-1 execution and later RC capacity validation. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E8-S2-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: Files outside story scope, unrelated runtime contracts, unrelated release-threshold policies, and unrelated QA evidence artifacts

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] Acceptance criteria, gate intent, and evidence expectations map to authoritative required reads.
- [x] Implementation plan is bounded to downstream subtask `E8-S2-T2`.
- [x] The note preserves the boundary between Tier-1 semantic safety execution and later benchmark/capacity work.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E8-S2-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

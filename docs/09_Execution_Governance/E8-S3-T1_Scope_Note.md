# E8-S3-T1 Scope Note - Benchmark and Capacity Contract Baseline

## Context

- Issue: `TextBridge-urf.9.3.1` (`E8-S3-T1`)
- Story: `E8-S3` - Benchmark stage budgets + E2E p95 + API capacity
- Sprint: `S7`
- Gate/Risk: `G-08/G-09`

## Scope Lock

### In Scope

1. Define the bounded subtask scope and contract baseline for `E8-S3` before benchmark/capacity implementation and evidence work start.
2. Produce an implementation plan for downstream subtask `E8-S3-T2`.
3. Map acceptance criteria, gate intent, verification expectations, and done evidence to authoritative QA and governance documents.
4. Lock the release boundary between `E8-S3` benchmark/capacity work and adjacent stories: Tier-1 execution remains `E8-S2`, while benchmark variance/soak and RC-pack assembly remain `E8-S4` and `E8-S5`.

### Out of Scope (Non-goals)

1. No runtime performance tuning, worker orchestration changes, queue-policy edits, or API contract changes in this subtask.
2. No execution of RC benchmark runs, pre-launch canary runs, or final release-signoff evidence generation in this subtask.
3. No changes to published gate thresholds, sample-size rules, variance policy, or launch authority policy outside the already approved governance documents.
4. No expansion into unrelated stories such as preview/export contract work (`E5-S9`), observability-pack implementation (`E7-S5`), benchmark variance/soak triage (`E8-S4`), or RC pack/rehearsal assembly (`E8-S5`).

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E8-S3-T1`.

## Required Output 2: Implementation Plan (for `E8-S3-T2`)

1. Build or finalize the story-owned benchmark and capacity execution substrate for `E8-S3`: commands, harness glue, and evidence paths needed to measure stage budgets, `E2E p95`, throughput, queue envelope, and concurrent render capacity on the approved 8GB profile.
2. Keep downstream implementation narrow to QA/governance artifacts, focused scripts, test harness wiring, and story-scoped evidence outputs; do not fold in unrelated runtime feature work that belongs to dependency stories.
3. Preserve the canonical release boundary for downstream implementation: `E8-S3` owns `G-08/G-09` benchmark and capacity proof, while semantic Tier-1 release blockers stay in `E8-S2`, and variance/soak interpretation plus RC-pack completeness stay in `E8-S4` and `E8-S5`.
4. Carry forward the dependency contract from the implementation plan: `E8-S3` may consume runtime behavior and observability outputs from `E5-S9` and `E7-S5`, but it must not restate or replace those story contracts; downstream evidence should cite their approved outputs when benchmark/capacity results depend on mode split or telemetry naming.
5. Prepare downstream evidence inputs for `E8-S3-T2`: benchmark artifact paths, dataset/workload metadata (`dataset_manifest_version`, `expansion_seed`, `domain_mix`, total pages), queue-depth/drain measurements, and any assumptions that `E8-S3-T3` must preserve for RC and pre-launch canary closure.
6. Ensure downstream verification support can prove the published `G-08/G-09` thresholds without over-claiming readiness from the minimum 40-page golden set; RC capacity evidence must stay tied to the `>= 200` page, 2-domain expansion protocol.

## Canonical Benchmark and Capacity Boundary

1. `E8-S3` owns benchmark stage budgets, `E2E p95`, throughput, queue envelope, and concurrent render capacity evidence on the approved 8GB baseline.
2. `E8-S3` is the benchmark/capacity story for `G-08/G-09`; it is not the Tier-1 semantic safety story (`E8-S2`), the variance/soak triage story (`E8-S4`), or the RC-pack assembly story (`E8-S5`).
3. The minimum 40-page golden set is valid for semantic regression and baseline calibration, but it is not sufficient for `G-09`; RC capacity evidence must use the expansion protocol with workload `>= 200` pages across `UI` and `MANGA`.
4. Final `G-09` evidence must include the pre-launch canary requirement and must preserve the published queue/backpressure expectations rather than inventing a story-local interpretation.
5. Downstream benchmark artifacts must remain traceable to authoritative gate, QA, and baseline documents so later release-pack work can consume them without redefining thresholds or evidence ownership.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E8-S3` objective, acceptance criteria (`E2E p95 <= 15s`, throughput/queue envelope per `D-002/D-003`, `>= 200` page RC workload, pre-launch canary), gate linkage (`G-08/G-09`), dependency chain, and story evidence target. |
| Story-level subtask contract, read-budget discipline, and closure requirements for T1 work | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Defines the S4-S8 execution contract, anti-overread rules, and the requirement that every AC/gate/evidence claim map to required reads. |
| Benchmark/capacity protocol, stage-budget thresholds, and RC workload expansion rules | `docs/08_Testing_QA/Quality_Assurance.md` | Canonical QA source for mandatory stage budgets, `E2E p95`, and the `>= 200` page, 2-domain RC capacity workload expansion protocol. |
| Gate discipline, evidence expectations, and pre-launch canary requirement for `G-08/G-09` | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines pass/fail thresholds, sample size, execution mode, evidence expectations, variance handling, and the requirement that `G-09` spans RC plus pre-launch canary. |
| Approved 8GB baseline, measurement protocol, queue envelope, and capacity metrics that downstream evidence must report | `docs/09_Execution_Governance/Performance_and_Capacity_Baseline_8GB.md` | Defines the benchmark environment, baseline measurement protocol, target thresholds, queue/drain envelope, metadata fields, and RC capacity reporting minimums for `G-08/G-09`. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E8-S3-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: `apps/**`, `services/**`, `packages/**`, `infra/**`, unrelated `E8` story artifacts, and files outside `E8-S3` scope

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] Acceptance criteria, gate intent, and done-evidence expectations map to authoritative required reads.
- [x] Implementation plan is bounded to downstream subtask `E8-S3-T2`.
- [x] The note preserves the boundary between Tier-1 semantic safety, benchmark/capacity proof, variance/soak analysis, and RC-pack assembly.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E8-S3-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

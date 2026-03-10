# E4-S8-T1 Scope Note - Fixture Governance and Provider-Version Drift Alerts

## Context

- Issue: `TextBridge-urf.5.8.1` (`E4-S8-T1`)
- Story: `E4-S8` - Fixture governance + provider-version drift alerts
- Sprint: `S4`
- Gate/Risk: `Regression control`

## Scope Lock

### In Scope

1. Define the subtask boundary and contract baseline for fixture governance and provider-version drift handling before implementation.
2. Produce an implementation plan for downstream subtask `E4-S8-T2`.
3. Map acceptance criteria, gate intent, verification expectations, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No runtime implementation changes to Stage 1-4 pipeline logic, provider adapters, or render semantics in this subtask.
2. No edits to unrelated benchmark thresholds, release gates, or QA capacity policy outside story `E4-S8`.
3. No expansion into broader dataset curation, golden-set sizing, or RC evidence-pack generation beyond the fixture-governance boundary needed to control regression drift.
4. No changes to stories outside the deterministic-fixture and provider-version traceability boundary for `E4-S8`.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E4-S8-T1`.

## Required Output 2: Implementation Plan (for `E4-S8-T2`)

1. Define a versioned fixture-governance protocol for Stage 1-4 deterministic suites so fixture additions, updates, rebaselines, and retirements require explicit review with rationale and ownership.
2. Tie fixture governance to the existing `deterministicManifest` contract, especially `providerModelVersion`, `providerPayloadVersion`, `adapterVersion`, `layoutPolicyVersion`, `inpaintPolicyVersion`, and `algoVersion`, so semantic baselines can be compared against the exact provider/policy envelope that produced them.
3. Specify drift-detection rules that distinguish expected baseline changes from regression signals, with trend alerts that surface repeated provider-version or payload-version movement before release evidence becomes stale.
4. Keep drift-alert outputs focused on regression control and traceability, not on changing public API payloads or expanding release-threshold policy in this story.
5. Add focused verification for governance coverage, manifest-version completeness, and alert-trigger conditions across fixture updates and provider-version changes.
6. Prepare downstream evidence for `E4-S8-T2`: governed fixture inventory or protocol artifact, drift-alert logic/report output, reviewer checkpoints, and assumptions for how provider-version shifts trigger baseline review.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E4-S8` acceptance criteria (`Co versioning/review/update protocol va trend alert`), gate/risk (`Regression control`), and evidence target (`Fixture governance pack`). |
| Story-level execution contract for this subtask | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Defines the S4-S8 source-map rules, read-budget discipline, AC-to-read coverage requirement, and mandatory subtask metadata contract. |
| Deterministic manifest fields and provider-version traceability boundary | `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` | Canonical pipeline spec defines `deterministicManifest`, including `providerModelVersion` and `providerPayloadVersion`, and requires version changes to trigger controlled semantic regression review. |
| Pipeline-level determinism and traceability principles | `docs/05_AI_Engines/Pipelines.md` | Defines the requirement that pipeline business-semantics decisions remain traceable through versioned deterministic controls. |
| Verification style for fixtures, determinism, and manifest completeness | `docs/08_Testing_QA/Quality_Assurance.md`; `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | QA defines deterministic-suite and manifest-completeness expectations, while gate policy defines evidence discipline and regression-control posture for release blockers. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E4-S8-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: Files outside story scope, unrelated contracts, unrelated release thresholds, unrelated runtime/QA artifacts

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] Acceptance criteria, gate intent, and evidence expectations map to authoritative required reads.
- [x] Implementation plan is bounded to downstream subtask `E4-S8-T2`.
- [x] No-touch boundary is preserved for unrelated files outside story `E4-S8`.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E4-S8-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

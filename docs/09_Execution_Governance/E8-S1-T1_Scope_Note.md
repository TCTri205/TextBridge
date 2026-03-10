# E8-S1-T1 Scope Note - Golden-Set MVP Minimum and Dataset Integrity Baseline

## Context

- Issue: `TextBridge-urf.9.1.1` (`E8-S1-T1`)
- Story: `E8-S1` - Golden-set MVP minimum (`UI 20`, `MANGA 20`, boundary fixtures)
- Sprint: `S7`
- Gate/Risk: `QA baseline`

## Scope Lock

### In Scope

1. Define the subtask boundary and contract baseline for the MVP minimum golden-set before implementation starts.
2. Produce an implementation plan for downstream subtask `E8-S1-T2`.
3. Map acceptance criteria, gate intent, verification expectations, and done evidence to authoritative documents.
4. Lock the minimum QA baseline that downstream work must preserve: `UI=20`, `MANGA=20`, plus boundary fixtures required for threshold-sensitive coverage and dataset-integrity review.

### Out of Scope (Non-goals)

1. No runtime implementation changes to API handlers, workers, frontend rendering flows, or queue orchestration in this subtask.
2. No execution of full Tier-1 suites, RC benchmark runs, or release-signoff evidence generation in this subtask.
3. No retuning of gate thresholds, capacity targets, or benchmark workload policy outside the already published QA and governance documents.
4. No expansion into non-MVP domains, broad fixture-library growth beyond the MVP minimum, or changes to unrelated story contracts outside `E8-S1`.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E8-S1-T1`.

## Required Output 2: Implementation Plan (for `E8-S1-T2`)

1. Create the repo-local golden-set substrate needed for `E8-S1`: dataset manifest structure, domain inventory for `UI` and `MANGA`, and explicit boundary-fixture slots for threshold-sensitive coverage.
2. Encode dataset-integrity checks that cover label drift, domain balance, and freshness so downstream verification can prove the story acceptance criterion deterministically.
3. Keep the implementation surface narrow to story-owned QA/governance artifacts, scripts, and focused tests; do not fold in unrelated runtime features or RC-scale execution logic.
4. Preserve the canonical MVP minimum from governance docs: the 40-page semantic baseline (`UI 20`, `MANGA 20`) is mandatory for golden-set validation, while capacity expansion to `>= 200` pages remains a later `G-09` concern and must not be conflated with `E8-S1`.
5. Add focused tests or harness checks for manifest completeness, integrity-rule evaluation, and boundary-fixture coverage so `E8-S1-T3` can attach evidence without redefining the contract.
6. Prepare downstream evidence for `E8-S1-T2`: touched scope list, integrity-check outputs, and any assumptions the `E8-S1-T3` verification artifact must cite.

## Canonical QA Boundary

1. `E8-S1` establishes the minimum golden-set and integrity baseline only; it does not by itself satisfy full Tier-1 release execution.
2. The MVP minimum semantic dataset is `UI 20`, `MANGA 20`, plus boundary fixtures; this is the baseline for release-candidate semantic runs.
3. Capacity gate `G-09` requires a later expanded workload of `>= 200` pages, so downstream `E8-S1` work must not misstate the 40-page minimum as capacity sufficiency.
4. Dataset integrity must remain reviewable through explicit manifest and validation artifacts covering label drift, domain balance, and freshness.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E8-S1` objective, acceptance criterion (`Dataset integrity pass (label drift/domain balance/freshness)`), gate/risk (`QA baseline`), and evidence target (`Dataset manifest + validation report`). |
| Story-level subtask contract, read-budget discipline, and closure requirements for T1 work | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Defines the S4-S8 extension rules, anti-overread contract, and mandatory AC/gate/evidence mapping for subtask closure. |
| Golden-set minimum, Tier-1 baseline, and dataset-integrity verification posture | `docs/08_Testing_QA/Quality_Assurance.md` | Defines the MVP minimum golden-set (`UI 20`, `MANGA 20`, boundary fixtures), Tier-1 release-blocker scope, and the distinction between semantic baseline and later RC capacity expansion. |
| Gate discipline for QA baseline evidence and hard-blocker interpretation | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines pass/fail evidence discipline, hard-blocker handling, and the requirement that release-gate claims remain tied to explicit metrics and evidence. |
| 8GB baseline and the separation between golden-set minimum and capacity workload expansion | `docs/09_Execution_Governance/Performance_and_Capacity_Baseline_8GB.md` | Defines the benchmark environment minimum (`UI 20`, `MANGA 20`, boundary fixtures) and states that RC capacity validity requires expanded workload beyond the minimum semantic set. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E8-S1-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: Files outside story scope, unrelated runtime contracts, unrelated release-threshold policies, and unrelated QA evidence artifacts

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] Acceptance criteria, gate intent, and evidence expectations map to authoritative required reads.
- [x] Implementation plan is bounded to downstream subtask `E8-S1-T2`.
- [x] The note preserves the distinction between MVP minimum semantic coverage and later RC capacity expansion.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E8-S1-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

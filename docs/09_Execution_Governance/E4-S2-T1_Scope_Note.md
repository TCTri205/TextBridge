# E4-S2-T1 Scope Note - Deterministic `block_id` Strategy

## Context

- Issue: `TextBridge-urf.5.2.1` (`E4-S2-T1`)
- Story: `E4-S2` - Deterministic `block_id` strategy
- Sprint: `S4`
- Gate/Risk: `G-07 prep`

## Scope Lock

### In Scope

1. Define the subtask boundary and contract baseline for deterministic `block_id` behavior.
2. Produce an implementation plan for downstream subtask `E4-S2-T2`.
3. Map acceptance criteria, gate intent, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No runtime implementation changes for `block_id` generation in this subtask.
2. No edits to unrelated contracts, governance indexes, or story scopes outside `E4-S2`.
3. No validator, reading-order, or anchor-render behavior changes except where they define the contract dependency for deterministic identity.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E4-S2-T1`.

## Required Output 2: Implementation Plan (for `E4-S2-T2`)

1. Define a canonical `block_id` generation strategy that depends only on normalized input plus versioned `deterministic_manifest`, not provider runtime chunk order.
2. Normalize the identity inputs used by `block_id` generation so the same document/configuration produces the same ordering and identifiers across repeated runs.
3. Version the `block_id` algorithm contract so any future identity-affecting change requires an explicit canonical version bump and regression review.
4. Enforce deterministic ordering before emitting or persisting block identities anywhere downstream that depends on `block_id` stability.
5. Add focused deterministic tests proving same input plus same config yields the same `block_id` set and ordering across repeated runs.
6. Prepare implementation evidence for `E4-S2-T2`: code diff summary, deterministic test output, and note of any manifest/version assumptions needed for `G-07` evidence.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E4-S2` objective, acceptance criteria, gate/risk, and story-level evidence target for deterministic `block_id` behavior. |
| Subtask execution contract for S4-S8 stories | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source for subtask metadata requirements, read budget, AC/read coverage rule, and verification/done-evidence discipline for S4-S8 execution. |
| Deterministic `block_id`, anchor identity, ordering, and manifest requirements | `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` | Canonical pipeline specification for stable `block_id`, tie-break ordering, validator order, anchor identity, and `deterministic_manifest` contract. |
| Pipeline-level deterministic business semantics | `docs/05_AI_Engines/Pipelines.md` | States that pipeline business semantics must be traceable via a versioned `deterministic_manifest`, which constrains identity generation design. |
| Gate pass/fail policy for deterministic semantics | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines `G-07` as the determinism semantic gate and the required evidence style (`Determinism report + manifest audit`). |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E4-S2-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: Files outside story scope, unrelated contracts, governance index files

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC/gate intent maps to authoritative required reads without exceeding the read budget.
- [x] Implementation plan is bounded to downstream subtask `E4-S2-T2`.
- [x] No-touch boundary is preserved for unrelated contracts and governance indexes.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E4-S2-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

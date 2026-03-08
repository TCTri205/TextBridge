# E2-S4-T1 Scope Note - Stale-Write Guard Spec + Contract Alignment

## Context

- Issue: `TextBridge-urf.3.4.1` (`E2-S4-T1`)
- Story: `E2-S4` - Stale-write guard cho `baseSnapshotId`
- Sprint: `S2`
- Gate/Risk: `G-06 prep`

## Scope Lock

### In Scope

1. Define subtask boundaries for stale-write guard spec/contract alignment before implementation.
2. Produce implementation plan for downstream subtask `E2-S4-T2`.
3. Map acceptance criteria, gate intent, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No API handler or database migration changes in this subtask.
2. No execution of snapshot conflict integration suites in this subtask.
3. No edits to OpenAPI narrative docs unless a contract gap is proven.
4. No updates to gate threshold/policy definitions.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E2-S4-T1`.

## Required Output 2: Implementation Plan (for E2-S4-T2)

1. Enforce stale-write guard check in `PATCH /layout` path so patch only succeeds when `base_snapshot_id`/snapshot version aligns with current editable snapshot.
2. Preserve transaction checkpoint discipline for patch flow: validate `baseSnapshotId` before materializing new draft snapshot and atomically updating `documents.current_snapshot_id`.
3. Standardize domain conflict semantics at DB/API boundary so stale requests are rejected and mapped to `ERROR_SNAPSHOT_CONFLICT` (no best-effort overwrite path).
4. Ensure persistence chain traceability for stale-write decisions (`base_snapshot_id` reference integrity and conflict-safe snapshot creation behavior).
5. Add focused verification coverage for multi-tab stale patch rejection and explicit no-silent-overwrite evidence required by story gate prep (`G-06`).
6. Prepare artifacts for `E2-S4-T3` (test outputs, conflict traces, and checklist evidence linked to issue).

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E2-S4` objective, AC wording, gate intent (`G-06 prep`), and evidence direction for snapshot conflict safety. |
| Story-level execution contract (required reads/outputs/verification/no-touch) | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source-map row for `E2-S4`, including required outputs and done-evidence expectations. |
| DB-level stale-write invariants and conflict semantics | `docs/03_Database_Design/Database_Schema.md` | Defines stale-write guard expectations (`base_snapshot_id`/version alignment), transactional notes, and no-silent-overwrite invariant intent. |
| Lifecycle/transaction state semantics for patch and conflict behavior | `docs/02_Architecture/Data_Flow_and_States.md` | Defines `PATCH /layout` checkpoint sequence, required `baseSnapshotId`, and `ERROR_SNAPSHOT_CONFLICT` semantics for stale requests. |
| Physical persistence contract for `base_snapshot_id` and guard rule expression | `docs/03_Database_Design/Database_Physical_Schema_V21.md` | Provides implementation-level mapping and explicit reject rule when `base_snapshot_id` mismatches `documents.current_snapshot_id`. |
| Gate threshold and pass/fail expectations for snapshot conflict safety | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines `G-06` pass/fail framing and required evidence style for snapshot conflict safety. |

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC and gate intent are mapped to authoritative sources.
- [x] Implementation plan is constrained to `E2-S4-T2` and respects non-goals.
- [x] No-touch boundary is preserved (no OpenAPI narrative edits in this scope note).

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E2-S4-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

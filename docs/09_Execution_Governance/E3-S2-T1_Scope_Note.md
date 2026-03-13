# E3-S2-T1 Scope Note - Layout Contract Baseline

## Context

- Issue: `TextBridge-urf.4.2.1` (`E3-S2-T1`)
- Story: `E3-S2` - `GET/PATCH /layout` + validator + conflict payload
- Sprint: `S2`
- Gate/Risk: `G-06`

## Scope Lock

### In Scope

1. Define the bounded subtask scope and contract baseline for `E3-S2` before downstream implementation starts.
2. Produce an implementation plan for downstream subtask `E3-S2-T2`.
3. Map acceptance criteria, verification intent, and done evidence to the authoritative API, frontend, and governance documents listed by the task.
4. Lock the contract boundary that downstream runtime work must preserve: `E3-S2` owns `GET/PATCH /layout`, stale-write validation via `baseSnapshotId`, and the canonical `ERROR_SNAPSHOT_CONFLICT` payload required by downstream frontend save/conflict flows.

### Out of Scope (Non-goals)

1. No runtime endpoint implementation, persistence changes, validator code, or test harness changes are performed in this subtask.
2. No frontend autosave, debounce, merge UX, or conflict resolution behavior is implemented here; those remain downstream in `E6-S2` and `E6-S3`.
3. No changes to unrelated API stories such as `/blocks`, `/render`, upload URLs, or auth/session bootstrap are performed in this subtask.
4. No README or index documentation edits are made unless a later evidence artifact requires a link, consistent with the task no-touch rule.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E3-S2-T1`.

## Required Output 2: Implementation Plan (for `E3-S2-T2`)

1. Implement `GET /v2/documents/{documentId}/layout` so it returns the current editable layout snapshot shape expected by the published OpenAPI and frontend contracts, including snapshot identity and layout payload fields consumed by the editor.
2. Implement `PATCH /v2/documents/{documentId}/layout` with strict `baseSnapshotId` validation so stale writes are rejected rather than silently overwriting newer snapshots.
3. Return the canonical conflict payload for stale writes with `ERROR_SNAPSHOT_CONFLICT`, `expectedSnapshotId`, `providedBaseSnapshotId`, and `latestSnapshotId` exactly as required by the API and frontend contracts.
4. Keep downstream runtime work scoped to the layout contract, validator behavior, and focused verification for conflict-safe saves; do not absorb frontend debounce/conflict UX or unrelated rendering/document APIs.
5. Add focused tests for happy-path layout retrieval/patch, validator rejects, and snapshot-conflict responses so `E3-S2-T3` can build verification evidence on a stable contract surface.
6. Preserve cross-doc naming consistency for `baseSnapshotId`, snapshot identity fields, and public conflict payload semantics so frontend editor state mapping remains contract-safe.

## Canonical Story Boundary

1. `docs/implement_plan.md` defines `E3-S2` as the API story that owns `GET/PATCH /layout`, stale-write safety based on `baseSnapshotId`, and the canonical `ERROR_SNAPSHOT_CONFLICT` payload required for save safety.
2. `docs/04_API_Contracts/openapi.v2.1.full.yaml` is the authoritative endpoint contract for `/v2/documents/{documentId}/layout`, including the response envelope, patch request schema, and conflict error payload.
3. `docs/04_API_Contracts/Schemas.md` defines the semantic rule that `baseSnapshotId` is a required precondition token and that mismatches must reject without creating a new snapshot.
4. `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md` defines how the frontend consumes `layout.snapshotId`, `layout.markdown`, and `ERROR_SNAPSHOT_CONFLICT`, so API implementation must preserve these public-facing field names and meanings.
5. `docs/implement_plan.md` sequences `E3-S2` ahead of `E6-S2` and `E6-S3`, so this story must provide the stable backend conflict contract while leaving client debounce and conflict UX to those downstream frontend stories.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within task scope for `GET/PATCH /layout` and stale-write safety | `docs/implement_plan.md` | Defines `E3-S2`, its acceptance criteria for the conflict payload, the `G-06` risk, story sequencing, and expected verification/evidence intent. |
| Story-specific source-of-truth set, evidence expectation, and read-budget discipline | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Maps `E3-S2` to the required docs, the expected `GET/PATCH /layout` evidence surface, and the conflict payload fields that must remain canonical. |
| Public API contract for layout retrieval and patch | `docs/04_API_Contracts/openapi.v2.1.full.yaml` | Defines the route, request schema, success response shape, and conflict error response for `/v2/documents/{documentId}/layout`. |
| Snapshot conflict semantics for `baseSnapshotId` | `docs/04_API_Contracts/Schemas.md` | Declares that `baseSnapshotId` is mandatory for patch safety and that stale writes must reject with `ERROR_SNAPSHOT_CONFLICT` instead of creating a new snapshot. |
| Frontend consumption of layout snapshot fields and conflict payload | `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md` | Defines the client-side field names and conflict-handling expectations that the API contract must satisfy without introducing a story-local translation layer. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E3-S2-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: `apps/**`, `services/**`, `packages/**`, `infra/**`, `README*`, index docs unless artifact linking is required, and files outside `E3-S2` scope

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] Acceptance criteria, verification intent, and done evidence are mapped to the task's authoritative required reads.
- [x] The downstream implementation plan stays bounded to `E3-S2-T2`.
- [x] The note preserves the boundary between backend layout contract ownership (`E3-S2`) and downstream frontend save/conflict UX (`E6-S2`, `E6-S3`).

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E3-S2-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

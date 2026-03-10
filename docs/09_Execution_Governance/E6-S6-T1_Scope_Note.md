# E6-S6-T1 Scope Note - Unsaved Changes Guard and Degraded-Network UX Boundary

## Context

- Issue: `TextBridge-urf.7.6.1` (`E6-S6-T1`)
- Story: `E6-S6` - Unsaved-changes guard + degraded-network UX
- Sprint: `S6`
- Gate/Risk: `User safety`

## Scope Lock

### In Scope

1. Define the bounded subtask scope for frontend safety behavior that prevents silent state loss during reload, close, route navigation, or degraded-network persistence conditions.
2. Produce an implementation plan for downstream subtask `E6-S6-T2`.
3. Map acceptance criteria, gate intent, and done evidence to the canonical API, frontend contract, and governance documents.
4. Record the UX/runtime boundary that downstream work must preserve: local draft state remains recoverable, server conflict/backpressure signals remain authoritative, and degraded-network handling must not hide save failures or silently discard edits.

### Out of Scope (Non-goals)

1. No runtime implementation changes to editor state, autosave, polling, routing guards, or persistence code in this subtask.
2. No changes to unrelated frontend stories such as virtualization, operator diagnostics, auth/workspace UX, or large-document performance guardrails.
3. No changes to public API contract semantics beyond documenting how existing `/layout` conflict and `Retry-After` signals constrain downstream UI behavior.
4. No policy edits for release thresholds, benchmark targets, or non-frontend gates outside the user-safety scope of `E6-S6`.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E6-S6-T1`.

## Required Output 2: Implementation Plan (for `E6-S6-T2`)

1. Add a navigation/reload/close safety guard that warns only when `hasUnsavedChanges=true` and a local draft diverges from the latest server-backed snapshot.
2. Keep local draft state isolated from persisted snapshot state so degraded save attempts, offline transitions, or background-tab conditions cannot silently mark edits as saved.
3. Treat server signals as authoritative during degraded-network flow: `Retry-After` controls job polling cadence, and `ERROR_SNAPSHOT_CONFLICT` stops blind retry/persist until refresh or merge is completed.
4. Preserve explicit save-state semantics in UI contracts: `idle`, `debouncing`, `saving`, `saved`, `conflict`, and `error` must remain distinguishable so warning banners and route guards are driven by real persistence state.
5. Add focused verification for downstream closure: FE safety tests covering reload/close/navigation prompts, degraded-network persistence failure visibility, conflict recovery hold behavior, and server-driven polling backpressure compliance.
6. Keep implementation scoped to `apps/web` and directly related support paths only; do not mix unrelated API/runtime work into the `E6-S6` implementation commit.

## Canonical UX Boundary

1. Story-level AC from `docs/implement_plan.md` is user-safety oriented: reload, close, or navigation must not lose unsaved state without an explicit warning.
2. Frontend contract already exposes `hasUnsavedChanges` and `saveStatus`, which are the canonical inputs for route guards, unload warnings, and degraded persistence UI.
3. `PATCH /layout` conflict handling is server-authoritative through `baseSnapshotId` and `409 Snapshot conflict`; the UI must stop autopersist and require refresh/merge instead of retrying blindly.
4. `GET /v2/jobs/{jobId}` `Retry-After` remains authoritative under degraded-network or backpressure conditions; local polling cadence is fallback only when the header is absent.
5. Degraded-network UX may defer or fail persistence, but it must never misrepresent unsaved local edits as durably stored on the server.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E6-S6` objective, acceptance criteria, risk posture, and required evidence target (`FE E2E safety tests`). |
| Public API conflict and backpressure semantics that the UI must obey | `docs/04_API_Contracts/openapi.v2.1.full.yaml` | Canonical source for `PATCH /layout` conflict payloads and `GET /v2/jobs/{jobId}` `Retry-After` behavior. |
| Frontend state model for unsaved-change and degraded-network handling | `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md` | Normative UI-facing contract for `hasUnsavedChanges`, `saveStatus`, and server-driven polling behavior. |
| Scope-note and subtask-document obligations for a T1 docs task | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Requires bounded scope, AC/gate coverage, and issue-linked artifact discipline for task closure. |
| Gate posture for user-safety and operational enforcement | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Establishes gate intent and reinforces that server backpressure semantics cannot be ignored in verification. |
| Optional implementation-level UI composition reference | `docs/06_Frontend_Design/Component_Architecture.md` | Clarifies how local draft state, polling rules, and conflict-safe editing are expected to compose in the frontend architecture. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E6-S6-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: `apps/web/**`, unrelated API/runtime stories, and files outside `E6-S6` scope

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] Acceptance criteria, gate intent, and done-evidence sources are mapped to authoritative documents.
- [x] Implementation plan is bounded to downstream `E6-S6-T2` scope.
- [x] The note locks user-safety semantics without expanding into runtime implementation or unrelated FE stories.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E6-S6-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

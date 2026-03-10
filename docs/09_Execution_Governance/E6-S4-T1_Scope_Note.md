# E6-S4-T1 Scope Note - Render CTA States and Polling Cadence Boundary

## Context

- Issue: `TextBridge-urf.7.4.1` (`E6-S4-T1`)
- Story: `E6-S4` - Render CTA states theo active job semantics + polling cadence
- Sprint: `S9`
- Gate/Risk: `UI correctness`

## Scope Lock

### In Scope

1. Define the subtask boundary for frontend render CTA state derivation and active-job polling behavior before implementation.
2. Produce an implementation plan for downstream subtask `E6-S4-T2`.
3. Map acceptance criteria, gate intent, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No runtime API, DB, or worker behavior changes in this subtask.
2. No changes to unrelated frontend stories such as export/download, operator mode, or snapshot merge UX beyond what is required to respect active-job semantics.
3. No README or docs index updates outside this story scope.
4. No gate threshold or polling policy edits.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E6-S4-T1`.

## Required Output 2: Implementation Plan (for E6-S4-T2)

1. Implement deterministic render CTA state derivation so `renderActionState` is computed from validator result, snapshot mutability, and active job state only.
2. Ensure the render CTA is blocked when mapping is invalid, when the current snapshot is `LOCKED` or `ARCHIVED`, and when an active render job is in `PENDING` or `RUNNING`.
3. Make the editor follow the existing active job instead of attempting to create a second job when the backend reports `ERROR_RENDER_ALREADY_IN_PROGRESS`.
4. Implement or wire adaptive polling cadence for `GET /v2/jobs/{jobId}` with local fallback by status and authoritative override from `Retry-After` when present.
5. Reduce polling frequency for background-tab scenarios without breaking terminal-state visibility for `COMPLETED` or `FAILED`.
6. Add focused verification covering render CTA state transitions, active-job follow behavior, and `Retry-After` polling/backpressure handling.
7. Produce closure evidence for `E6-S4-T2` with implementation summary and verification output suitable for UI correctness review.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E6-S4` as the story for render CTA states and polling cadence within the sprint roadmap and frontend safety track. |
| Story-level execution contract (required outputs/verification/done evidence/no-touch) | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Defines the subtask metadata contract and S9-S12 extension rules that govern this task's read budget, verification discipline, and done evidence. |
| Canonical frontend state model for render CTA blocking and polling behavior | `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md` | Defines `EditorV21State`, `renderActionState`, polling policy, `Retry-After` precedence, and conflict-safe frontend behavior. |
| Component-level frontend responsibility boundary for render controls and active-job follow semantics | `docs/06_Frontend_Design/Component_Architecture.md` | Assigns render/retry ownership to `<RenderController>` and states that polling cadence and active-job handling must follow server and lifecycle semantics. |
| Public API contract for active job conflict and server-driven polling hints | `docs/04_API_Contracts/openapi.v2.1.full.yaml` | Defines `ERROR_RENDER_ALREADY_IN_PROGRESS`, `activeJobId` semantics, and `Retry-After` on `GET /v2/jobs/{jobId}`. |
| Verification expectations for polling backpressure and UI correctness evidence | `docs/08_Testing_QA/Quality_Assurance.md`; `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines polling backpressure checks, terminal-state visibility expectations, and the evidence discipline required for release-relevant UI behavior. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E6-S4-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: `docs/README.md`, unrelated contract docs, and files outside story scope

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC and gate intent are mapped to authoritative source documents.
- [x] Implementation plan is bounded to downstream `E6-S4-T2` scope.
- [x] No-touch boundary is preserved for unrelated docs and contracts.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E6-S4-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

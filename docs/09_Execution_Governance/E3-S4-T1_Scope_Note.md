# E3-S4-T1 Scope Note - Render Guard Contract Baseline

## Context

- Issue: `TextBridge-urf.4.4.1` (`E3-S4-T1`)
- Story: `E3-S4` - `POST /v2/render` idempotency + active-job guard + lock snapshot
- Sprint: `S3`
- Gate/Risk: `G-04/G-05`

## Scope Lock

### In Scope

1. Define the bounded subtask scope and contract baseline for `E3-S4` before downstream implementation starts.
2. Produce an implementation plan for downstream subtask `E3-S4-T2`.
3. Map acceptance criteria, verification intent, and done evidence to authoritative API, database, frontend, and governance documents required by the task.
4. Lock the render-guard boundary that downstream runtime work must preserve: `E3-S4` owns `POST /v2/render` request guardrails for idempotent replay, idempotency-key conflict detection, single active render job protection, and render submission against the correct snapshot.

### Out of Scope (Non-goals)

1. No runtime endpoint implementation, DB migration, worker lease/reaper work, or render execution changes are performed in this subtask.
2. No frontend presentation or render progress UI changes are made; this subtask is limited to the backend contract and downstream runtime plan.
3. No changes to unrelated API stories such as layout patching, job polling, webhook delivery, or quota/rate-limit stories are performed here.
4. No FE presentation docs are edited, consistent with the task no-touch rule.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E3-S4-T1`.

## Required Output 2: Implementation Plan (for `E3-S4-T2`)

1. Implement `POST /v2/render` so successful requests create or replay a render job using the public request/response shape published in OpenAPI and frontend contracts.
2. Enforce scope-safe idempotency semantics: same business scope plus same request payload must replay the existing job, while idempotency-key reuse with different payload must reject with canonical `ERROR_IDEMPOTENCY_CONFLICT`.
3. Enforce the active-job guard so a document cannot start a second render while an existing job is still `PENDING` or `RUNNING`; conflicting submissions must surface the canonical active-render error response.
4. Lock render submission to the correct snapshot so downstream implementation preserves snapshot immutability and does not render from a stale or untracked layout revision.
5. Add focused tests for success, idempotent replay, key-reuse conflict, active-job conflict, and snapshot-lock semantics so `E3-S4-T3` can build downstream verification evidence on a stable contract surface.
6. Keep downstream runtime work bounded to render submission guardrails and immediate verification; do not absorb frontend status UX, webhook handling, or worker-stage recovery flows that belong to other stories.

## Canonical Story Boundary

1. `docs/implement_plan.md` defines `E3-S4` as the API story that owns `POST /v2/render` guardrails for idempotency, active-job protection, and snapshot-safe render submission.
2. `docs/04_API_Contracts/openapi.v2.1.full.yaml` is the authoritative endpoint contract for `/v2/render`, including the render request schema, success response, and conflict error examples for active-job and idempotency-key violations.
3. `docs/04_API_Contracts/Schemas.md` defines the semantic invariants behind render safety: deterministic manifest traceability, active render safety, and business-scope idempotency with conflict detection for reused keys and mismatched payloads.
4. `docs/03_Database_Design/Database_Schema.md` defines the DB-level ownership of the active-render and replay guarantees through `render_jobs`, `documents.active_render_job_id`, replay scope indexes, idempotency-key indexes, and transaction locking expectations.
5. `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md` constrains the public fields and error codes consumed by the frontend, so backend runtime work must preserve canonical `ERROR_IDEMPOTENCY_CONFLICT` and render action state semantics without introducing a client-side compatibility layer.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within task scope for render idempotency, active-job guard, and snapshot-safe submission | `docs/implement_plan.md` | Defines `E3-S4`, its guardrail intent, sprint placement, and downstream dependency on E2 idempotency/single-active/snapshot-safety stories. |
| Public API contract for `POST /v2/render` | `docs/04_API_Contracts/openapi.v2.1.full.yaml` | Defines the route, request payload, success response, and canonical conflict payload examples for active render and idempotency-key mismatches. |
| Semantic rules for idempotency and active render safety | `docs/04_API_Contracts/Schemas.md` | Declares replay scope semantics, key-reuse conflict behavior, and the invariant that an active render must replay or reject rather than create parallel jobs. |
| DB-level enforcement boundary for single-active render and replay scope | `docs/03_Database_Design/Database_Schema.md` | Defines the `render_jobs` indexes, active-job pointer model, and transaction-lock expectations required to keep API semantics race-safe. |
| Frontend consumption of render request/result state and canonical error codes | `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md` | Defines render request fields, action-state expectations, and canonical error-code handling that the API contract must satisfy. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E3-S4-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: `apps/**`, `services/**`, `packages/**`, `infra/**`, `docs/06_Frontend_Design/**`, files outside `E3-S4` scope

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] Acceptance criteria, verification intent, and done evidence map to the task's authoritative required reads.
- [x] The downstream implementation plan stays bounded to `E3-S4-T2`.
- [x] The note preserves the boundary between backend render guard ownership (`E3-S4`) and downstream frontend/render-worker concerns.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E3-S4-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

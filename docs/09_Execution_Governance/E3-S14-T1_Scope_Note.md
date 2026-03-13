# E3-S14-T1 Scope Note - Presigned Upload Contract Boundary

## Context

- Issue: `TextBridge-urf.4.14.1` (`E3-S14-T1`)
- Story: `E3-S14` - `POST /v2/documents/upload-urls` presigned upload contract
- Sprint: `S3`
- Gate/Risk: `Upload boundary + workspace safety`

## Scope Lock

### In Scope

1. Define the bounded subtask scope and contract baseline for `E3-S14` before downstream implementation starts.
2. Produce an implementation plan for downstream subtask `E3-S14-T2`.
3. Map acceptance criteria, upload-boundary intent, verification expectations, and done evidence to authoritative API, architecture, frontend interface, and governance documents.
4. Lock the story boundary that downstream work must preserve: `E3-S14` owns the presigned upload contract and workspace-isolated reject behavior, while frontend intake UX and parse handoff remain downstream consumers in `E6-S10`.

### Out of Scope (Non-goals)

1. No runtime endpoint implementation, storage provisioning, auth middleware changes, or queue/worker changes are performed in this subtask.
2. No upload-flow UI work, drag-drop/file-picker behavior, progress/retry/cancel states, or parse handoff UX changes are performed in this subtask.
3. No changes to unrelated API stories such as auth/session bootstrap (`E3-S6`), document listing/history retrieval (`E3-S15`), or webhook/upload-adjacent runtime work outside this contract boundary.
4. No edits to frontend component docs unless the contract boundary forces a documented interface change beyond the existing request/response definitions.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E3-S14-T1`.

## Required Output 2: Implementation Plan (for `E3-S14-T2`)

1. Implement the `POST /v2/documents/upload-urls` contract in runtime-owned paths that return a presigned upload URL plus `objectKey`, `expiresAt`, `requiredHeaders`, `maxSizeBytes`, and `allowedContentTypes` consistent with published API and frontend interface contracts.
2. Enforce the upload-boundary guardrails promised by `docs/implement_plan.md`: invalid MIME, oversized payloads, and cross-workspace access attempts must reject cleanly without issuing a usable presigned upload handoff.
3. Preserve workspace-safe request context by requiring bearer auth plus `X-Workspace-Id`, and ensure downstream implementation keeps audit trace coverage for `workspace_id`, `actor_id`, `object_key`, and `expires_at`.
4. Keep downstream implementation scoped to the upload-URL contract and its direct verification surface; do not absorb frontend intake flow work that belongs to `E6-S10` or broader deployment/runbook work.
5. Add focused contract and negative-path tests for success response shape, content-type and size constraints, auth/workspace isolation behavior, and any required audit evidence hooks.
6. Keep request/response naming aligned across OpenAPI and frontend interface docs so `E6-S10` can consume the contract without introducing a story-local compatibility layer.

## Canonical Story Boundary

1. `docs/implement_plan.md` defines `E3-S14` as the API story that owns presigned upload URL generation, object key and expiry constraints, content-type restrictions, and reject behavior for MIME/size/cross-workspace violations.
2. `docs/02_Architecture/Data_Flow_and_States.md` anchors the upload lifecycle boundary: successful upload advances the document into the `UPLOADED` state, but this story only owns the intake contract leading into that lifecycle, not parse execution or later render stages.
3. `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md` defines the frontend-facing request and response shape for `UploadUrlRequestV2` and `UploadUrlResponseV2`; downstream runtime work must satisfy this interface without shifting upload UX responsibilities into `E3-S14`.
4. `docs/implement_plan.md` explicitly sequences `E3-S14` before `E6-S10`, so this story must provide a stable presigned handoff contract that the frontend intake flow can consume, while remaining independent from progress/retry/cancel UI semantics.
5. `docs/04_API_Contracts/Schemas.md` establishes the release-critical audit trace expectations (`request_id`, `actor_id`, `workspace_id`, `endpoint`, `result_code`) that downstream implementation must preserve when upload URL creation succeeds or rejects.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E3-S14` outcome, acceptance criteria for presigned URL/object key/expiry/content-type constraints, reject behavior for MIME/size/cross-workspace violations, gate/risk, sequencing, and expected evidence. |
| Story-level subtask contract, read-budget discipline, and required-reads verification rules | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Declares `E3-S14` source-of-truth documents, expected implementation/test evidence, and the rule that T1 output must lock the subtask boundary without overreaching into adjacent stories. |
| Public API boundary for `POST /v2/documents/upload-urls` | `docs/04_API_Contracts/openapi.v2.1.full.yaml` | Defines the endpoint path, auth/workspace header requirement, request body contract, success envelope, and supported error responses for the upload-URL API. |
| Lifecycle boundary between upload completion and later parse/render stages | `docs/02_Architecture/Data_Flow_and_States.md` | Defines the end-to-end state transition where successful upload yields `UPLOADED`, which constrains this story to intake-handoff semantics rather than later pipeline execution. |
| Frontend request/response contract consumed by downstream intake flow | `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md` | Defines `UploadUrlRequestV2`, `UploadUrlResponseV2`, and `X-Workspace-Id` request context headers, which together constrain the stable interface expected by `E6-S10`. |
| Audit trace and workspace-safe request evidence expectations | `docs/04_API_Contracts/Schemas.md` | Defines required release-critical trace fields and auditability expectations that downstream implementation must preserve for allow/reject paths. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E3-S14-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: `apps/**`, `services/**`, `packages/**`, `infra/**`, frontend component docs unless contract impact is proven, and files outside `E3-S14` scope

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] Acceptance criteria, upload-boundary intent, verification expectations, and done evidence map to authoritative required reads.
- [x] Implementation plan is bounded to downstream `E3-S14-T2` scope.
- [x] The note preserves the boundary between presigned upload contract ownership (`E3-S14`) and frontend upload intake/parse handoff flow (`E6-S10`).

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E3-S14-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

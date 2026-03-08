# E3-S5-T1 Scope Note - GET Job Safe Status Model Boundary

## Context

- Issue: `TextBridge-urf.4.5.1` (`E3-S5-T1`)
- Story: `E3-S5` - Implement `GET /v2/jobs/{jobId}` safe status model
- Sprint: `S3`
- Gate/Risk: `Contract safety`

## Scope Lock

### In Scope

1. Define subtask boundary for safe `GET /v2/jobs/{jobId}` status-model behavior before implementation.
2. Produce implementation plan for downstream subtask `E3-S5-T2`.
3. Map acceptance criteria, gate intent, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No runtime handler or persistence changes in this subtask.
2. No auth/workspace policy redesign outside existing `/v2` contract envelope.
3. No README/index documentation updates.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E3-S5-T1`.

## Required Output 2: Implementation Plan (for E3-S5-T2)

1. Implement safe status response model for `GET /v2/jobs/{jobId}` with canonical public fields only.
2. Preserve strict workspace-bound lookup semantics so cross-workspace job access is rejected.
3. Return canonical `401/403/404` contract responses for auth/authorization/not-found paths.
4. Ensure response payload excludes lease tokens, retry internals, and provider-only traces.
5. Add focused contract tests covering status lifecycle payloads and negative access scenarios.
6. Capture closure evidence bundle for `E3-S5-T2`: implementation diff summary, test output, and issue-linked proof.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E3` API orchestration objectives and sprint execution expectations for story/task completion. |
| Story-level execution contract (required outputs/verification/done evidence/no-touch) | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source-map row for `E3-S5`, including required output `Safe GET /v2/jobs/{jobId} response model` and verification intent `Job status contract tests`. |
| Endpoint-level API contract and canonical error envelope | `docs/04_API_Contracts/openapi.v2.1.full.yaml`; `docs/04_API_Contracts/Schemas.md` | Defines `/v2/jobs/{jobId}` request/response shape, status values, and public error semantics. |
| Contract safety threshold and release gate behavior | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines pass/fail evidence discipline for contract-safe delivery and blocker handling. |
| Frontend caller expectations for job polling payloads | `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md` | Ensures payload and error behavior remain compatible with frontend polling and status display flows. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E3-S5-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: `docs/README.md` and other docs index/readme pages

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC/gate intent mapped to authoritative required reads.
- [x] Implementation plan is bounded to downstream `E3-S5-T2` scope.
- [x] No-touch boundary preserved for README/index docs.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E3-S5-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

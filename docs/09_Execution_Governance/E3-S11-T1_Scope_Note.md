# E3-S11-T1 Scope Note - Request Limits Contract Boundary

## Context

- Issue: `TextBridge-urf.4.11.1` (`E3-S11-T1`)
- Story: `E3-S11` - Request limits (`payload_size`, `max_page_count`, `timeout`)
- Sprint: `S3`
- Gate/Risk: `Safety/perf`

## Scope Lock

### In Scope

1. Define subtask boundary for request-limit semantics before implementation.
2. Produce implementation plan for downstream subtask `E3-S11-T2`.
3. Map acceptance criteria, gate intent, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No runtime API handler changes in this subtask.
2. No frontend UX behavior redesign.
3. No database schema or retention policy changes.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E3-S11-T1`.

## Required Output 2: Implementation Plan (for E3-S11-T2)

1. Enforce request-size guardrails at API boundary before heavy processing starts: reject payloads exceeding canonical `payload_size` threshold.
2. Enforce page-count guardrails at parse/render entrypoints: reject requests where `max_page_count` is exceeded.
3. Enforce timeout budget semantics for request handling and async orchestration handoff to avoid runaway processing.
4. Return canonical error responses for limit violations using existing error envelope semantics; avoid leaking internal diagnostics.
5. Add focused negative tests covering oversize payload, over-page-count requests, and timeout budget violations.
6. Capture closure evidence bundle for `E3-S11-T2`: implementation diff summary, limit-test output, and issue-linked proof.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines story taxonomy, sprint planning context, and execution expectations for `E3` API safety stories. |
| Story-level execution contract (required outputs/verification/done evidence/no-touch) | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source-map row for `E3-S11`, including required output `Request limit enforcement` and verification intent `Limit test suite`. |
| Public API contract boundary and error-envelope behavior | `docs/04_API_Contracts/openapi.v2.1.full.yaml`; `docs/04_API_Contracts/Schemas.md` | Authoritative source for request/response contracts and canonical error envelope constraints for `/v2` endpoints. |
| Cross-surface contract alignment with frontend callers | `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md` | Defines frontend-facing expectations so limit errors remain contract-safe for client handling. |
| Gate and pass/fail discipline for safety/perf evidence | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines release governance criteria for evidence-backed verification and non-regression behavior. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E3-S11-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: `docs/06_Frontend_Design/**` (except read-only references), database design docs

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC/gate intent mapped to authoritative required reads.
- [x] Implementation plan is bounded to downstream `E3-S11-T2` scope.
- [x] No-touch boundary preserved.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E3-S11-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

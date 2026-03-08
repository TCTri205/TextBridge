# E2-S3-T1 Scope Note - Idempotency Storage Semantics Baseline

## Context

- Issue: `TextBridge-urf.3.3.1` (`E2-S3-T1`)
- Story: `E2-S3` - Idempotency storage semantics
- Sprint: `S2`
- Gate/Risk: `G-04`

## Scope Lock

### In Scope

1. Define the subtask boundary for idempotency storage semantics before implementation.
2. Produce an implementation plan for downstream subtask `E2-S3-T2`.
3. Map acceptance criteria, gate intent, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No application handler or database migration implementation changes in this subtask.
2. No execution of idempotency/concurrency test suites in this subtask.
3. No updates to FE docs or governance index files.
4. No edits to gate threshold or policy definitions.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E2-S3-T1`.

## Required Output 2: Implementation Plan (for E2-S3-T2)

1. Enforce dual idempotency semantics at the persistence layer: canonical replay scope `workspace_id + endpoint + actor_id + request_hash`, and key-reuse conflict scope `workspace_id + endpoint + actor_id + idempotency_key_hash`.
2. Implement replay semantics so same scope with same request hash returns the same `job_id` without creating duplicate job rows.
3. Implement conflict semantics so same idempotency key with different request payload/hash returns domain conflict mapped to `ERROR_IDEMPOTENCY_CONFLICT`.
4. Ensure actor identity used in idempotency scope is materialized and non-ambiguous at API boundary mapping (`actor_id` not null/implicit).
5. Add focused tests for replay and negative conflict paths, including contract-level negative case coverage for the 409 conflict code.
6. Prepare evidence artifacts required by `E2-S3-T3` (test outputs and conflict/replay proof traces).

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines E2-S3 objective, AC wording, gate reference (`G-04`), and required evidence direction for idempotency semantics. |
| Story-level required output + verification contract for E2-S3 | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source-map row for E2-S3 required reads/outputs, verification route, done evidence, and no-touch boundary. |
| DB-level idempotency uniqueness and replay semantics baseline | `docs/03_Database_Design/Database_Schema.md` | Defines idempotency unique scope and canonical business-to-DB scope mapping, including actor identity constraints and hot-path notes. |
| API-visible conflict contract for key-reuse mismatch | `docs/04_API_Contracts/openapi.v2.1.full.yaml` | Defines 409 error payload and `ERROR_IDEMPOTENCY_CONFLICT` code required for contract-consistent negative behavior. |
| Physical mapping details for key/hash persistence and field mapping | `docs/03_Database_Design/Database_Physical_Schema_V21.md` | Optional-read source for API<->DB mapping and storage notes (`idempotency_key_hash`, `request_hash`) to keep implementation contract-safe. |

### Clarification (post-close alignment)

- This closed scope note is superseded by canonical wording in `docs/03_Database_Design/Database_Schema.md` and `docs/04_API_Contracts/openapi.md` for replay-vs-conflict source-of-truth semantics.

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC and gate intent are mapped to authoritative sources.
- [x] Implementation plan is bounded to `E2-S3-T2` and constrained by non-goals.
- [x] No-touch boundary is preserved (no FE docs or governance index edits).

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E2-S3-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

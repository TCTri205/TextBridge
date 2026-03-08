# E2-S2-T1 Scope Note - Single-Active Render Job Contract Baseline

## Context

- Issue: `TextBridge-urf.3.2.1` (`E2-S2-T1`)
- Story: `E2-S2` - Single-active render job per document
- Sprint: `S1`
- Gate/Risk: `G-05`

## Scope Lock

### In Scope

1. Define subtask boundary for single-active render job enforcement before implementation.
2. Produce implementation plan for downstream subtask `E2-S2-T2`.
3. Map acceptance criteria, gate intent, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No application/API handler implementation changes in this subtask.
2. No direct migration execution or load-run execution in this subtask.
3. No README/index updates outside story scope.
4. No gate threshold/policy edits.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E2-S2-T1`.

## Required Output 2: Implementation Plan (for E2-S2-T2)

1. Implement DB-level protection that guarantees at most one active render job (`PENDING` or `RUNNING`) per `document_id` at any time.
2. Align job-creation transaction behavior so contention paths either reuse a valid idempotent job or fail with canonical in-progress semantics (no duplicate active rows).
3. Ensure scope for uniqueness and contention handling remains consistent with idempotency scope fields (`workspace_id`, `endpoint`, `actor_id`, `idempotency_key_hash`) while preserving single-active-per-document invariant.
4. Add/update focused DB and integration tests for concurrent create/claim paths to prove duplicate active job count remains `0`.
5. Produce implementation evidence for `E2-S2-T3` handoff (query/report artifacts and test outputs suitable for contention suite proof).

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines MVP invariants and story/task execution discipline, including single-active render job reliability requirement. |
| Story-level required output + verification contract for E2-S2 | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source map row for E2-S2 required outputs, verification route, and no-touch boundary. |
| Single-active render job invariant and constraint expectations | `docs/03_Database_Design/Database_Schema.md` | Defines logical invariant that a document must not have more than one active render job and outlines partial-unique strategy. |
| Physical DB enforcement shape and index contract | `docs/03_Database_Design/Database_Physical_Schema_V21.md` | Specifies implementation-ready active-job partial unique index and related render job fields. |
| Gate pass/fail semantics for contention correctness | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines `G-05` threshold (`duplicate active jobs/document = 0`) and evidence expectations for concurrency/contention validation. |

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC and gate intent are mapped to required authoritative sources.
- [x] Implementation plan is bounded to `E2-S2-T2` and constrained by non-goals.
- [x] No-touch boundary (README/index docs not related) is preserved.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E2-S2-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

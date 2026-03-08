# E2-S1-T1 Scope Note - Schema + Lifecycle Contract Baseline

## Context

- Issue: `TextBridge-urf.3.1.1` (`E2-S1-T1`)
- Story: `E2-S1` - Schema core + lifecycle constraints + immutable snapshot trigger
- Sprint: `S1`
- Gate/Risk: `G-03`

## Scope Lock

### In Scope

1. Define the subtask boundary for schema/lifecycle baseline before implementation.
2. Produce an implementation plan for downstream subtask `E2-S1-T2`.
3. Map acceptance criteria, gate intent, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No application/runtime code changes in this subtask.
2. No direct schema migration execution in this subtask.
3. No FE docs or launch docs edits.
4. No gate threshold/policy edits.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E2-S1-T1`.

## Required Output 2: Implementation Plan (for E2-S1-T2)

1. Define and implement DB-level lifecycle invariants for `document_layout_snapshots.status` (`DRAFT`, `LOCKED`, `ARCHIVED`) with invalid transition rejection.
2. Enforce immutable behavior for `ARCHIVED` snapshots (reject update/delete operations once archived).
3. Ensure trigger/constraint behavior keeps `is_read_only` synchronized with lifecycle status semantics.
4. Add or update deterministic DB invariant tests for:
   - invalid lifecycle transition rejection
   - `ARCHIVED` read-only enforcement
   - no silent mutation path on archived snapshots
5. Produce evidence artifacts and command outputs that satisfy `G-03` expectations for the story.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines E2-S1 objective, AC intent, evidence expectations, and sprint/delivery framing. |
| Required reads/outputs/verification/no-touch discipline for E2-S1 | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source-map row for E2-S1 task execution contract. |
| Core schema and invariant requirements | `docs/03_Database_Design/Database_Schema.md` | Defines canonical schema rules, lifecycle constraints, trigger expectations, and invariant intent. |
| Physical DB contract for implementation | `docs/03_Database_Design/Database_Physical_Schema_V21.md` | Specifies enum set, columns, constraints, and implementation-ready PostgreSQL behavior. |
| Lifecycle and transition semantics | `docs/02_Architecture/Data_Flow_and_States.md` | Defines legal state machines and lifecycle transition behavior across document/snapshot/job flows. |
| Gate pass/fail policy for DB invariants | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines `G-03` threshold (`invalid transition count = 0`) and expected evidence type. |

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC and gate intent are mapped to required authoritative sources.
- [x] Implementation plan is scoped for `E2-S1-T2` and constrained by non-goals.
- [x] No-touch boundary (FE docs and launch docs) is preserved.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E2-S1-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

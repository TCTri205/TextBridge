# E2-S7-T1 Scope Note - Retention/Purge Invariant Safety Boundary

## Context

- Issue: `TextBridge-urf.3.7.1` (`E2-S7-T1`)
- Story: `E2-S7` - Retention/purge jobs khong pha invariants
- Sprint: `S2`
- Gate/Risk: `Data safety`

## Scope Lock

### In Scope

1. Define subtask boundaries for retention/purge policy and verification artifacts before implementation.
2. Produce implementation plan for downstream subtask `E2-S7-T2`.
3. Map acceptance criteria, verification intent, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No direct schema migration or production data mutation in this subtask.
2. No retention job runtime execution in this subtask.
3. No changes to product roadmap documents.
4. No unrelated gate-threshold or SLA edits.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E2-S7-T1`.

## Required Output 2: Implementation Plan (for E2-S7-T2)

1. Define canonical retention/purge policy by artifact class and lifecycle stage, with explicit keep/delete rules and legal/audit boundaries.
2. Define invariant checks before purge: snapshot chain integrity, audit pointer preservation, and document/job linkage consistency.
3. Specify deterministic verification log format for purge runs: timestamp, environment, selector, candidate count, deleted count, skipped count, reason codes.
4. Define pass/fail criteria for retention verification aligned with data-safety gate intent: no broken audit/lifecycle pointers after purge.
5. Define rollback/abort handling when verification detects invariant violations.
6. Prepare evidence checklist for downstream closure: policy artifact, verification command output, invariant check summary, issue linkage.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E2-S7` objective, acceptance criteria (`purge khong pha audit/lifecycle pointers`), and gate/risk focus on data safety. |
| Story-level execution contract (required outputs/verification/done evidence/no-touch) | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source-map row for `E2-S7`: required output `Retention/purge policy + verification logs` and verification expectation `Retention verification checks`. |
| Snapshot/lifecycle and retention-related invariants | `docs/03_Database_Design/Database_Schema.md` | Defines lifecycle and integrity constraints (`snapshots`, `revisions`, `jobs`, audit chain) that purge policy must preserve. |
| Deployment/operations baseline for retention and cleanup execution | `docs/07_Infrastructure_DevOps/Deployment.md` | Defines storage/compliance retention windows and cleanup audit requirements used to shape safe purge behavior. |
| Data-safety risk framing (optional deepening) | `docs/07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md` | Provides operational risk context and mitigation expectations for destructive maintenance jobs. |

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC and verification/gate intent are mapped to authoritative sources.
- [x] Implementation plan is constrained to downstream `E2-S7-T2` scope.
- [x] No-touch boundary is preserved (no product roadmap document edits).

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E2-S7-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

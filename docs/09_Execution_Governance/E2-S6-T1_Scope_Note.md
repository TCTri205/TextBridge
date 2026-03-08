# E2-S6-T1 Scope Note - Migration Rollback/Forward Protocol Boundary

## Context

- Issue: `TextBridge-urf.3.6.1` (`E2-S6-T1`)
- Story: `E2-S6` - Migration rollback/forward protocol cho critical migrations
- Sprint: `S2`
- Gate/Risk: `Release safety`

## Scope Lock

### In Scope

1. Define subtask boundaries for rollback/forward protocol documentation before implementation and drill execution.
2. Produce implementation plan for downstream subtask `E2-S6-T2`.
3. Map acceptance criteria, verification intent, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No database migration script/code changes in this subtask.
2. No staging drill execution in this subtask.
3. No gate threshold/policy edits.
4. No API/FE contract document updates unrelated to migration operations.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E2-S6-T1`.

## Required Output 2: Implementation Plan (for E2-S6-T2)

1. Define preflight checklist for rollback drill: target migration version, backup/restore readiness, owner approvals, and stop conditions.
2. Draft canonical rollback/forward playbook flow for critical migrations: `prepare -> apply forward -> validate -> rollback drill -> re-forward -> post-check`.
3. Specify command-level execution log format to capture each step deterministically (timestamp, environment, command, result, operator).
4. Define pass/fail criteria for staging rollback drill aligned with release safety expectations (rollback success, schema integrity, service health recovery).
5. Capture risk controls and abort criteria during drill (timebox, mismatch detection, and escalation path).
6. Produce evidence package checklist for `E2-S6-T3` readiness: playbook artifact, command logs, validation summary, and issue linkage.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E2-S6` objective, acceptance criteria (`drill rollback thanh cong tren staging`), gate/risk intent, and story evidence direction. |
| Story-level execution contract (required outputs/verification/done evidence/no-touch) | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source-map row for `E2-S6` including `Migration rollback/forward playbook + drill log` and verification expectation `Rollback drill command log`. |
| Physical DB invariants and forward-only transition behavior affected by migration operations | `docs/03_Database_Design/Database_Physical_Schema_V21.md` | Defines trigger contracts and forward-only transition constraints that rollback/forward procedure must preserve. |
| Logical DB lifecycle invariants and non-rollback constraints | `docs/03_Database_Design/Database_Schema.md` | Defines lifecycle invariants and prohibited rollback transitions to prevent unsafe migration behavior. |
| Deployment and runbook operational baseline for environments and release operations | `docs/07_Infrastructure_DevOps/Deployment.md` | Provides runtime/operations guardrails and release checklist context used to shape safe drill execution. |
| Gate evidence/pass-fail framing for release safety checks | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines pass/fail evidence discipline and blocker policy for release-critical verification artifacts. |

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC and verification/gate intent are mapped to authoritative sources.
- [x] Implementation plan is constrained to downstream `E2-S6-T2` scope.
- [x] No-touch boundary is preserved (no unrelated API/FE contract edits).

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E2-S6-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

# E2-S8-T1 Scope Note - Index Health and Alert Boundary

## Context

- Issue: `TextBridge-urf.3.8.1` (`E2-S8-T1`)
- Story: `E2-S8` - Index health/cardinality monitoring + threshold alerts
- Sprint: `S2`
- Gate/Risk: `Performance operability`

## Scope Lock

### In Scope

1. Define subtask boundaries for index/cardinality monitoring and threshold alerting before implementation.
2. Produce implementation plan for downstream subtask `E2-S8-T2`.
3. Map acceptance criteria, verification intent, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No production schema migration or index rebuild in this subtask.
2. No runtime alert rollout to production channels in this subtask.
3. No edits to governance sign-off documents.
4. No unrelated API/FE contract changes.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E2-S8-T1`.

## Required Output 2: Implementation Plan (for E2-S8-T2)

1. Define monitoring query set for index health and cardinality pressure on MVP critical tables/indexes.
2. Define threshold policy for RC load with explicit warning/critical levels and sampling cadence.
3. Define alert configuration artifacts (query definitions + threshold config) scoped to non-production-safe rollout.
4. Define focused verification steps: query execution sanity, threshold trigger simulation, and config validation checks.
5. Define pass/fail criteria aligned with story AC: alert thresholds exist and are executable for RC workload.
6. Define closure evidence bundle for `E2-S8-T2`: implementation diff summary, query outputs, alert config snapshot, issue linkage.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E2-S8` objective, acceptance criteria (`co query va nguong canh bao cho RC load`), and evidence direction. |
| Story-level execution contract (required outputs/verification/done evidence/no-touch) | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source-map row for `E2-S8`: required outputs `Monitoring queries + alert config` and verification `Query health checks + alert config validation`. |
| Physical schema/index structure and implementation constraints | `docs/03_Database_Design/Database_Physical_Schema_V21.md` | Provides implementation-facing table/index definitions needed to scope health/cardinality queries accurately. |
| Logical schema invariants and index/constraint intent | `docs/03_Database_Design/Database_Schema.md` | Establishes index/constraint rationale and hot-path expectations used to set meaningful monitoring dimensions. |
| Operational baseline for deployment and alerting context | `docs/07_Infrastructure_DevOps/Deployment.md` | Provides environment/operations context for where monitoring checks and alerts must be validated safely. |
| Gate pass/fail discipline for evidence quality | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines deterministic evidence and pass/fail expectations for gate-impact work. |

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC and verification/gate intent are mapped to authoritative sources.
- [x] Implementation plan is constrained to downstream `E2-S8-T2` scope.
- [x] No-touch boundary is preserved (no governance sign-off docs edits).

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E2-S8-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

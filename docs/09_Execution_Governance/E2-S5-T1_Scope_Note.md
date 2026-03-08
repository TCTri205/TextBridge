# E2-S5-T1 Scope Note - Lease/Reaper Fencing Persistence Boundary

## Context

- Issue: `TextBridge-urf.3.5.1` (`E2-S5-T1`)
- Story: `E2-S5` - Lease/reaper fields + stale completion fencing persistence support
- Sprint: `S2`
- Gate/Risk: `Lifecycle correctness`

## Scope Lock

### In Scope

1. Define subtask boundaries for lease/reaper persistence and stale-completion fencing support before implementation.
2. Produce implementation plan for downstream subtask `E2-S5-T2`.
3. Map acceptance criteria, verification intent, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No runtime worker scheduling/reaper service implementation in this subtask.
2. No production data mutation or cleanup execution in this subtask.
3. No FE/UI documentation updates.
4. No unrelated contract/governance threshold edits.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E2-S5-T1`.

## Required Output 2: Implementation Plan (for E2-S5-T2)

1. Implement persistence fields for job lease and ownership tracking (`lease_expires_at`, `last_heartbeat_at`, `worker_lease_token`, `claim_version`) following logical and physical schema contracts.
2. Add or verify supporting indexes for reaper lookup and ownership fencing checks (`status + lease_expires_at`, `id + claim_version + worker_lease_token`).
3. Implement write-side fencing semantics so terminal writes and heartbeat updates require latest ownership token/version.
4. Define stale-completion rejection path where outdated worker completions are denied when `claim_version` or lease token no longer matches current owner.
5. Add migration and verification evidence for schema/index changes and ownership metadata behavior.
6. Prepare downstream evidence package checklist: migration output, DB verification query output, and stale-completion test evidence linked to issue.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E2-S5` objective and acceptance intent for lease/reaper fields plus stale completion fencing persistence support. |
| Story-level subtask execution contract (required outputs/verification/done evidence/no-touch) | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source-map row for `E2-S5` defines required output `Lease/reaper schema fields + migration evidence`, verification expectation, and no-touch boundary. |
| Logical lifecycle and ownership/fencing invariants | `docs/03_Database_Design/Database_Schema.md` | Defines lifecycle constraints and explicit invariant rules for lease expiry, ownership token checks, and monotonic `claim_version`. |
| Physical schema field and index contract for persistence layer | `docs/03_Database_Design/Database_Physical_Schema_V21.md` | Defines concrete column definitions and index statements for lease/reaper and fencing behavior. |
| Pass/fail and evidence discipline for gate reporting | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines evidence completeness and fail conditions when verification artifacts are missing or insufficient. |

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC and verification/gate intent are mapped to authoritative sources.
- [x] Implementation plan is constrained to downstream `E2-S5-T2` scope.
- [x] No-touch boundary is preserved (no FE/UI document edits).

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E2-S5-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

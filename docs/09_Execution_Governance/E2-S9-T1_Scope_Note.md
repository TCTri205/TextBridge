# E2-S9-T1 Scope Note - Provider Traceability Contract Boundary

## Context

- Issue: `TextBridge-urf.3.9.1` (`E2-S9-T1`)
- Story: `E2-S9` - Provider traceability persistence (`extraction_ingestions`, `adapter_events`, `payload_hash`) va pointer-only raw payload policy
- Sprint: `S2`
- Gate/Risk: `Forensic traceability`

## Scope Lock

### In Scope

1. Define subtask boundaries for traceability persistence and redaction-safe ingestion trail before implementation.
2. Produce implementation plan for downstream subtask `E2-S9-T2`.
3. Map acceptance criteria, verification intent, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No schema migration or runtime ingestion pipeline change in this subtask.
2. No FE docs or launch/governance runbook edits.
3. No policy threshold edits outside traceability scope.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E2-S9-T1`.

## Required Output 2: Implementation Plan (for E2-S9-T2)

1. Persist ingestion trace primitives for every extraction flow: `payload_hash`, pointer metadata, provider/version context.
2. Define adapter event trail coverage for normalization outcomes, including failure/event codes and redacted details.
3. Enforce pointer-only raw payload policy: no plain raw payload logging in API/app text logs.
4. Define redaction-safe evidence format for verification report: sampled rows, hash/pointer visibility, redaction checks.
5. Define pass/fail criteria for traceability verification aligned with story AC.
6. Define closure evidence bundle for `E2-S9-T2`: implementation diff summary, ingestion trace report, redaction spot-check output, issue linkage.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E2-S9` AC and evidence direction (`payload_hash`, pointer metadata, no raw payload plain text). |
| Story-level execution contract (required outputs/verification/done evidence/no-touch) | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source-map row for `E2-S9`: required output `Traceability persistence + redaction-safe ingestion trail evidence`. |
| Traceability persistence data model and retention constraints | `docs/03_Database_Design/Database_Schema.md` | Defines `extraction_ingestions`, `adapter_events`, `payload_hash`, and retention/audit boundaries. |
| Physical schema constraints for DB implementation | `docs/03_Database_Design/Database_Physical_Schema_V21.md` | Operational/physical schema authority for implementation-facing constraints. |
| Gate framing for pass/fail evidence discipline | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines release-quality pass/fail and evidence handling for gate-impact tasks. |
| Optional architecture semantics for provider/internal boundary | `docs/02_Architecture/System_Overview.md`; `docs/02_Architecture/Data_Flow_and_States.md` | Clarifies internal/provider data boundary and lifecycle context without widening public contract scope. |

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC and verification/gate intent are mapped to authoritative sources.
- [x] Implementation plan is constrained to downstream `E2-S9-T2` scope.
- [x] No-touch boundary is preserved (no FE docs or launch docs edits).

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E2-S9-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

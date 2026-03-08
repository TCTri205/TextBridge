# E3-S9-T1 Scope Note - Anti-Replay Contract Semantics Boundary

## Context

- Issue: `TextBridge-urf.4.9.1` (`E3-S9-T1`)
- Story: `E3-S9` - Anti-replay contract semantics (window `5` phut, skew `+-90s`) o API layer
- Sprint: `S3`
- Gate/Risk: `G-11 prep`

## Scope Lock

### In Scope

1. Define subtask boundary for anti-replay semantics before implementation.
2. Produce implementation plan for downstream subtask `E3-S9-T2`.
3. Map acceptance criteria, gate intent, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No runtime API-layer anti-replay implementation in this subtask.
2. No database design changes or persistence schema edits.
3. No unrelated webhook delivery/retry policy changes.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E3-S9-T1`.

## Required Output 2: Implementation Plan (for E3-S9-T2)

1. Implement API-layer anti-replay validator for signed callback-like requests using canonical replay window and skew semantics.
2. Enforce timestamp freshness with replay window `5` minutes and clock skew tolerance `+-90s`.
3. Add nonce/message uniqueness enforcement for the replay window and reject duplicate signatures or equivalent replay vectors.
4. Standardize rejection behavior to canonical auth/security error responses without leaking internal debug details.
5. Add negative contract tests that prove stale timestamp, future-skew breach, and replayed request handling.
6. Capture closure evidence bundle for `E3-S9-T2`: implementation diff summary, negative test output, and issue-linked proof.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E3-S9` AC: anti-replay semantics with window `5` phut and skew `+-90s`, and evidence intent for contract negative cases. |
| Story-level execution contract (required outputs/verification/done evidence/no-touch) | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source-map row for `E3-S9` and required output `Anti-replay contract semantics at API layer`. |
| API security and endpoint contract baseline | `docs/04_API_Contracts/openapi.v2.1.full.yaml`; `docs/04_API_Contracts/openapi.md`; `docs/04_API_Contracts/Schemas.md` | Defines `/v2` security envelope, request/response shape constraints, and contract-facing behavior that anti-replay handling must preserve. |
| Gate pass/fail and anti-replay threshold policy | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines `G-11` policy baseline including anti-replay window `5` phut and skew `+-90s`. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E3-S9-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: `docs/03_Database_Design/**`

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC/gate intent mapped to authoritative required reads.
- [x] Implementation plan is bounded to downstream `E3-S9-T2` scope.
- [x] No-touch boundary preserved for database design docs.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E3-S9-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

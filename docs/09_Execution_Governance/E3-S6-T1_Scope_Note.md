# E3-S6-T1 Scope Note - Authn/Authz + Workspace Isolation Contract Alignment

## Context

- Issue: `TextBridge-urf.4.6.1` (`E3-S6-T1`)
- Story: `E3-S6` - Authn/authz + workspace isolation cho tat ca `/v2` handlers
- Sprint: `S3`
- Gate/Risk: `Security/access control`

## Scope Lock

### In Scope

1. Define subtask boundaries for security-first implementation of authn/authz and workspace isolation across all `/v2` handlers.
2. Produce implementation plan for downstream subtask `E3-S6-T2`.
3. Map acceptance criteria, verification intent, and done evidence to authoritative docs.

### Out of Scope (Non-goals)

1. No runtime handler implementation change in this subtask.
2. No edits to non-security governance templates.
3. No unrelated API contract expansion outside current `/v2` boundary.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E3-S6-T1`.

## Required Output 2: Implementation Plan (for E3-S6-T2)

1. Apply auth middleware and authorization checks consistently on all public `/v2` handlers.
2. Enforce workspace isolation for resource-scoped endpoints (`documentId`, `jobId`) before business logic execution.
3. Standardize unauthorized and forbidden paths to canonical `401/403` contract responses.
4. Add negative tests for cross-workspace access and missing/invalid authentication tokens.
5. Verify no internal/provider-only fields are leaked in error or success payloads during security failures.
6. Prepare closure evidence for `E3-S6-T2`: changed handler inventory, auth/isolation test outputs, and issue-linked proof.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E3-S6` objective, must-have priority, and dependency context for auth/workspace safety. |
| Story-level execution contract (required outputs/verification/done evidence/no-touch) | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source-map row for `E3-S6` with required output `Authn/authz + workspace isolation across all /v2 handlers`. |
| Endpoint-level auth response contract for all `/v2` routes | `docs/04_API_Contracts/openapi.v2.1.full.yaml` | Declares `401/403` coverage and security scheme expectations across the `/v2` surface. |
| Canonical model constraints and public boundary behavior | `docs/04_API_Contracts/Schemas.md` | Defines payload semantics and scope constraints that must remain safe under auth/isolation enforcement. |
| FE compatibility context for auth errors and `/v2` usage | `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md` | Confirms frontend relies on `/v2` contracts and must receive stable auth error behavior. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E3-S6-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: `docs/09_Execution_Governance/Documentation_Templates_and_Owner_Checklists_V10.md` and other non-security governance templates

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC and verification/gate intent are mapped to authoritative sources.
- [x] Implementation plan is constrained to downstream `E3-S6-T2` scope.
- [x] No-touch boundary is preserved (no non-security governance template edits).

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E3-S6-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

# E6-S9-T1 Scope Note - Operator Mode and Permission Matrix Boundary

## Context

- Issue: `TextBridge-urf.7.9.1` (`E6-S9-T1`)
- Story: `E6-S9` - Operator mode (diagnostics-safe) va permission matrix
- Sprint: `S6`
- Gate/Risk: `Security + operations usability`

## Scope Lock

### In Scope

1. Define the bounded subtask scope for frontend operator mode so downstream implementation can surface diagnostics-safe operator views without expanding into unrelated FE or backend stories.
2. Produce an implementation plan for downstream subtask `E6-S9-T2`.
3. Map acceptance criteria, permission boundaries, and done evidence to the canonical frontend, API, and governance documents.
4. Record the operator-mode safety boundary that downstream work must preserve: `OPERATOR` mode may expose validator report summary, deterministic manifest summary, and telemetry-safe diagnostics, but must not expose raw provider payloads or bypass the canonical validator gate.

### Out of Scope (Non-goals)

1. No runtime implementation changes in this subtask to editor routes, API handlers, worker flows, or authorization systems.
2. No changes to unrelated frontend stories such as accessibility telemetry (`E6-S8`), large-document performance (`E6-S7`), upload/auth flows (`E6-S10`, `E6-S13`), or export/dashboard UX.
3. No edits to public `/v2` contract semantics beyond documenting the existing operator-safe payload boundary already present in canonical contracts.
4. No changes to security thresholds, release-gate definitions, or validator behavior outside the `E6-S9` story boundary.
5. No introduction of raw provider diagnostics, internal debug payloads, or any operator affordance that would let users bypass validation or mutate protected runtime state.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E6-S9-T1`.

## Required Output 2: Implementation Plan (for `E6-S9-T2`)

1. Add an `OPERATOR`-mode presentation layer in the frontend that inherits all `EDITOR` capabilities and conditionally reveals operator-safe summaries only.
2. Render the three sanctioned operator-visible data groups from canonical contracts: validator report summary, deterministic manifest summary, and telemetry-safe diagnostics.
3. Keep downstream implementation bounded to frontend-owned runtime paths and directly related FE tests or evidence artifacts; do not mix unrelated backend, worker, or governance changes into the `E6-S9` implementation commit.
4. Preserve canonical safety guarantees while adding the mode: `OPERATOR` users still cannot view raw provider payloads, edit provider-debug data, or bypass validator blocking before render.
5. Reuse existing contract fields for operator-safe visibility; if a missing field is discovered, raise a follow-up issue instead of widening the story scope ad hoc.
6. Prepare downstream closure evidence for `E6-S9-T2`: permission matrix tests plus a focused UI smoke demonstrating `EDITOR` versus `OPERATOR` mode differences without contract drift.

## Canonical Operator-Mode Boundary

1. Story-level acceptance for `E6-S9` is narrow: `OPERATOR` mode can view validator report, deterministic manifest summary, and telemetry-safe diagnostics only.
2. `OPERATOR` mode is additive to `EDITOR` mode, not a privileged escape hatch; it may reveal more runtime summaries but must not change canonical editability, validator gating, or `/v2` lifecycle semantics.
3. Existing API and frontend contracts already define the operator-visible payload shape through `operatorMetadata` and related summaries; downstream work must consume these fields rather than inventing a parallel diagnostics contract.
4. Diagnostics-safe visibility is constrained to summaries and pressure indicators; raw provider payloads and internal debug details remain explicitly out of scope.
5. Permission-matrix coverage for this story is a usability and security guardrail, not a substitute for backend authorization or a reason to relax gate policy.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E6-S9` objective, acceptance criterion for operator-safe visibility, gate/risk (`Security + operations usability`), and required evidence (`Permission matrix tests + UI mode smoke`). |
| Canonical operator-visible payload fields and summaries | `docs/04_API_Contracts/openapi.v2.1.full.yaml` | Normative API contract for `operatorMetadata`, including validator report summary, deterministic manifest summary, and `telemetrySafeDiagnostics`. |
| Frontend-consumed operator DTO/state shape that downstream UI must preserve | `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md` | Defines FE interfaces for `OperatorMetadataV2` and `RenderJobV2`, which are the frontend-facing boundary for safe operator diagnostics. |
| Permission and mode matrix semantics for `EDITOR` vs `OPERATOR` | `docs/06_Frontend_Design/Component_Architecture.md` | Canonical FE architecture document that states `OPERATOR` mode can see extra diagnostics-safe summaries while still being forbidden from viewing raw provider payloads or bypassing validator gates. |
| Subtask metadata contract and closure discipline for T1 scope-note work | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Requires bounded scope, explicit required outputs, AC-to-doc coverage, and issue-linked scope-note evidence before the task can close. |
| Gate posture and evidence discipline for security/usability-sensitive work | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Locks pass/fail governance so operator-mode work cannot redefine security expectations, evidence discipline, or gate thresholds. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E6-S9-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: `apps/**`, `services/**`, unrelated `E6` story artifacts, unrelated API/worker contracts, and files outside `E6-S9` scope

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] Acceptance criteria, permission boundaries, and done-evidence sources are mapped to authoritative documents.
- [x] Implementation plan is bounded to downstream subtask `E6-S9-T2`.
- [x] The note preserves canonical `OPERATOR` safety boundaries without widening `/v2` contracts or validator permissions.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E6-S9-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

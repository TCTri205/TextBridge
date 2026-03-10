# E6-S7-T1 Scope Note - Large-Document Virtualization and Local-8GB Perf Guardrail Boundary

## Context

- Issue: `TextBridge-urf.7.7.1` (`E6-S7-T1`)
- Story: `E6-S7` - Large-document virtualization + local-8GB perf guardrail
- Sprint: `S6`
- Gate/Risk: `FE performance`

## Scope Lock

### In Scope

1. Define the bounded subtask scope for frontend large-document handling so downstream implementation can improve editor-route performance without expanding into unrelated FE stories.
2. Produce an implementation plan for downstream subtask `E6-S7-T2`.
3. Map acceptance criteria, performance guardrail intent, and done evidence to the canonical API, frontend contract, and governance documents.
4. Record the frontend/runtime boundary that downstream work must preserve: viewport-based loading and virtualization may reduce client work, but they must not change snapshot-conflict semantics, block editability rules, or canonical `/v2` payload contracts.

### Out of Scope (Non-goals)

1. No runtime implementation changes to editor rendering, route loaders, query clients, or canvas libraries in this subtask.
2. No changes to unrelated frontend stories such as conflict handling (`E6-S2`, `E6-S3`), unsaved-change UX (`E6-S6`), operator diagnostics (`E6-S9`), upload flow (`E6-S10`), or dashboard/auth flows.
3. No changes to public API lifecycle semantics beyond documenting how existing `pageStart`, `pageEnd`, and `loadedPageRange` fields constrain downstream FE virtualization.
4. No edits to benchmark thresholds, release-gate pass/fail policy, or non-frontend runtime performance rules outside the scope of `E6-S7`.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E6-S7-T1`.

## Required Output 2: Implementation Plan (for `E6-S7-T2`)

1. Introduce viewport-aware rendering for the editor route so markdown/editor and canvas overlays do not hydrate the full large-document surface at once on the local 8GB baseline.
2. Use the canonical page-window contract for large documents: fetch and render blocks by `pageStart`/`pageEnd`, and keep `loadedPageRange` synchronized with what the UI actually has in memory.
3. Preserve canonical FE semantics while optimizing: `TEXT` remains the only editable block type, snapshot conflict handling still relies on `baseSnapshotId`, and degraded rendering must not hide warnings or errors.
4. Add a degraded mode trigger for large/high-density documents that reduces non-essential client work first, prioritizing edit, persist, and validator correctness over visual polish.
5. Keep implementation scoped to frontend-owned runtime paths and directly related support tests only; do not mix unrelated API/worker/perf-governance changes into the `E6-S7` implementation commit.
6. Prepare downstream evidence for closure: perf smoke measurements for the editor route on the local-8GB baseline, plus focused FE tests covering virtualization/windowing behavior and contract-safe state derivation.

## Canonical Frontend Boundary

1. Story-level AC in `docs/implement_plan.md` is narrow: the editor route must meet a perf smoke baseline on the local 8GB profile.
2. The public contract already supports windowed data access through `GET /v2/documents/{documentId}/blocks?pageStart&pageEnd` and `loadedPageRange`; downstream work must consume these fields rather than inventing a new FE-only pagination contract.
3. Frontend contract and component architecture already define the large-document strategy: page-windowed block fetching, editor virtualization, lazy loading of heavy editor/canvas code, and degraded mode for high block counts.
4. Performance optimization must not weaken correctness invariants: snapshot conflict semantics, validator-driven blocking, warning/error fidelity, and canonical block editability remain unchanged.
5. Local-8GB guardrails are UI/runtime efficiency constraints, not a license to lower release thresholds or bypass later benchmark evidence.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E6-S7` objective, acceptance criterion (`Editor route dat perf smoke baseline`), gate/risk (`FE performance`), and required evidence target (`Perf smoke report`). |
| Canonical public contract for windowed block access and loaded-page state | `docs/04_API_Contracts/openapi.v2.1.full.yaml` | Normative source for `GET /blocks` query parameters (`pageStart`, `pageEnd`) and `loadedPageRange` payload fields used by FE virtualization. |
| Frontend DTO/state contracts that downstream virtualization must preserve | `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md` | Defines FE-consumed DTOs and state shape, including `loadedPageRange` and telemetry-safe operator diagnostics that must not drift during perf work. |
| Subtask metadata contract and closure discipline for T1 scope-note work | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Requires bounded scope, AC/gate/doc mapping, and issue-linked scope-note evidence before the task can close. |
| Gate posture and evidence discipline for perf-sensitive work | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Locks release-gate policy so this story can improve FE perf without redefining pass/fail thresholds or bypassing evidence requirements. |
| Optional implementation-level FE composition and large-document strategy | `docs/06_Frontend_Design/Component_Architecture.md` | Clarifies the intended FE approach: lazy-load heavy editor/canvas code, fetch by page window, virtualize large documents, and degrade gracefully on high-density/8GB workloads. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E6-S7-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: `apps/**`, `services/**`, unrelated `E6` story artifacts, unrelated API/worker contracts, and files outside `E6-S7` scope

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] Acceptance criteria, perf-guardrail intent, and done-evidence sources are mapped to authoritative documents.
- [x] Implementation plan is bounded to downstream subtask `E6-S7-T2`.
- [x] The note preserves canonical `/v2` and FE-state semantics while defining optimization boundaries for large documents.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E6-S7-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

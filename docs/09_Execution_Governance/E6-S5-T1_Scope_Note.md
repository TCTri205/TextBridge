# E6-S5-T1 Scope Note - Warning/Error Surface Consistency Boundary

## Context

- Issue: `TextBridge-urf.7.5.1` (`E6-S5-T1`)
- Story: `E6-S5` - Warning/error surfaces dong nhat editor/canvas/panel
- Sprint: `S9`
- Gate/Risk: `Docs/contract consistency`

## Scope Lock

### In Scope

1. Define the subtask boundary for warning and error surface consistency across editor, canvas, and panel before implementation.
2. Produce an implementation plan for downstream subtask `E6-S5-T2`.
3. Map acceptance criteria, gate intent, and done evidence to authoritative documents.
4. Record the current semantic boundary between canonical warning/error payloads and frontend presentation surfaces so downstream work does not invent conflicting UI meanings.

### Out of Scope (Non-goals)

1. No runtime API, database, or worker behavior changes in this subtask.
2. No edits to public contract enums, payload schemas, or unrelated frontend stories in this subtask.
3. No operator-mode, export/download, or snapshot-conflict UX changes beyond the warning/error semantics already required by `E6-S5`.
4. No gate threshold or governance-policy changes.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E6-S5-T1`.

## Required Output 2: Implementation Plan (for E6-S5-T2)

1. Align frontend warning rendering so the same canonical `WarningV2` payload semantics are presented consistently in editor gutter state, canvas overlays, and the warning panel.
2. Preserve forward-compatible handling for unknown `WARN_*` codes by rendering them as generic warnings without dropping `message` or `blockId` context.
3. Align terminal error rendering with canonical `ApiErrorV2` and specialized frontend error detail contracts, especially for `ERROR_MAPPING_FAILED`, `ERROR_SNAPSHOT_CONFLICT`, and `ERROR_RENDER_ALREADY_IN_PROGRESS`.
4. Ensure mapping-related warnings and errors stay distinguishable: warning surfaces remain advisory while terminal errors continue to block save/render actions according to existing lifecycle rules.
5. Keep block-scoped warning context keyed by canonical `blockId` so editor/canvas/panel surfaces do not drift onto text-content-based heuristics.
6. Add focused semantic verification for warning/error parity across touched surfaces and record evidence for `python scripts/check_docs_consistency.py` plus markdown-link validation.
7. Produce closure evidence for `E6-S5-T2` with touched-path summary, semantic-check output, and proof that registry-aligned meanings did not drift across frontend surfaces.

## Current Semantic Boundary

1. Canonical warning payloads are represented as `WarningV2` collections on `BlockV2`, `LayoutDocumentV2`, and `RenderJobV2`; the frontend should reuse these payloads rather than introduce surface-specific warning schemas.
2. Canonical terminal errors are represented through `ApiErrorV2` and its specialized detail contracts; frontend presentation may vary by surface, but the meaning of each error code must remain registry-aligned.
3. Mapping failures are terminal error conditions with explicit details (`missingAnchors`, `duplicateAnchors`, `orphanAnchors`), while block/job warnings remain non-terminal informational signals unless existing state rules independently block actions.
4. Warning consistency for this story is about semantic parity across editor, canvas, and panel, not about inventing new warning categories or expanding the public contract.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E6-S5` as the story for warning/error surface consistency and sets `Docs/contract consistency` as the governing risk. |
| Story-level subtask contract, read-budget discipline, and verification/done-evidence rules | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Defines the mandatory subtask metadata contract and S9-S12 execution rules that govern this `T1` scope note. |
| Canonical warning and error DTOs consumed by frontend | `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md` | Defines `WarningV2`, `ApiErrorV2`, specialized error-detail contracts, forward-compatibility rules for unknown `WARN_*`/`ERROR_*`, and the state model that distinguishes blocking vs advisory conditions. |
| Machine-readable source of canonical warning/error payload shapes and registries | `docs/04_API_Contracts/openapi.v2.1.full.yaml` | Defines the canonical warning/error schema components and where warnings/errors appear on block, layout, job, and webhook payloads. |
| Gate intent for docs/contract consistency | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines `G-02` with `0` drift across state/error/warning/anchor/KPI semantics and therefore constrains `E6-S5` to preserve registry meaning. |
| UI surface-level consistency across editor, canvas, and warning panel | `docs/06_Frontend_Design/Component_Architecture.md` | States that warnings must display consistently across editor gutter, canvas overlay, and warning panel, and that UI must preserve canonical warning/error semantics. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E6-S5-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: `docs/README.md`, unrelated contract docs, and files outside story scope

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC and gate intent are mapped to authoritative source documents.
- [x] Implementation plan is bounded to downstream `E6-S5-T2` scope.
- [x] The note records the semantic boundary without changing public contract content.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E6-S5-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

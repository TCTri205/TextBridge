# E3-S3-T1 Scope Note - GET /blocks Canonical Payload and Editable Boundary

## Context

- Issue: `TextBridge-urf.4.3.1` (`E3-S3-T1`)
- Story: `E3-S3` - Implement `GET /blocks` canonical payload + editable boundary
- Sprint: `S3`
- Gate/Risk: `Contract consistency`

## Scope Lock

### In Scope

1. Define the subtask boundary for `GET /v2/documents/{documentId}/blocks` before implementation.
2. Produce an implementation plan for downstream subtask `E3-S3-T2`.
3. Map acceptance criteria and done evidence to authoritative required-read documents.
4. Record the current contract boundary between canonical block retrieval and editable layout state so `T2` does not invent a second editing surface.

### Out of Scope (Non-goals)

1. No runtime handler or persistence changes in this subtask.
2. No changes to public API/schema documents in this subtask.
3. No changes to frontend behavior beyond documenting the contract boundary for downstream implementation.
4. No edits to other governance documents beyond this scope-note artifact.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E3-S3-T1`.

## Required Output 2: Implementation Plan (for E3-S3-T2)

1. Implement `GET /v2/documents/{documentId}/blocks` using the existing `BlocksResponseEnvelopeV2` -> `BlocksDataV2` -> `BlockV2[]` contract shape, including support for `pageStart`, `pageEnd`, and `pageSize`.
2. Return canonical block data from the document-level block layer, preserving polygon-first geometry and stable `block_id` semantics already defined for `BlockV2`.
3. Enforce the editable boundary through existing contract rules: only `TEXT` blocks are editable through markdown anchors, while `FIGURE`, `TABLE`, and `DECORATIVE` remain read-only in MVP.
4. Keep `GET /blocks` and `GET/PATCH /layout` aligned: `/blocks` exposes canonical block retrieval, while editable state remains represented by `LayoutDocumentV2.markdown` plus `anchors`.
5. Add focused contract verification for block payload shape, paging/window metadata (`totalPages`, `loadedPageRange` when applicable), and the non-editable behavior of non-`TEXT` block types.
6. Capture closure evidence for `E3-S3-T2`: touched runtime/contract paths, endpoint schema test results, and proof that only `TEXT` participates in editable anchor flows.

## Current Contract Boundary

1. `GET /blocks` returns canonical `BlockV2` items and windowing metadata; it does not currently define a dedicated `editable` or `readOnly` field on `BlockV2`.
2. Editable behavior is expressed indirectly by contract: `TEXT` is the only block type that can participate in markdown anchor mapping, and `LayoutDocumentV2` is the public editable snapshot surface.
3. `T2` should therefore enforce the editable boundary via `blockType` and anchor/layout semantics, not by inventing a parallel editing contract unless the story explicitly requires a public contract update.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E3-S3` AC: `GET /blocks` canonical payload plus editable boundary, with `Contract consistency` as the story risk. |
| Endpoint path, query params, response envelope, and block payload shape | `docs/04_API_Contracts/openapi.v2.1.full.yaml` | Canonical machine-readable API contract for `/v2/documents/{documentId}/blocks`, its query parameters, and `BlocksResponseEnvelopeV2`. |
| Canonical block semantics and editable boundary by block type | `docs/04_API_Contracts/Schemas.md` | Defines `BlockV2`, states that only `TEXT` is editable in markdown, and binds anchors to valid `TEXT` blocks. |
| Narrative contract boundary between block retrieval and editable layout state | `docs/04_API_Contracts/openapi.md` | Explicitly states that `GET /blocks` returns canonical blocks and that only `TEXT` blocks are editable while non-text blocks remain read-only in MVP. |
| Frontend consumption model for blocks payload and layout anchors | `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md` | Confirms frontend consumes `BlocksDataV2.blocks: BlockV2[]`, uses the same `BlockTypeV2` enum, and models editability through `LayoutDocumentV2.anchors` rather than a block-level editable flag. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E3-S3-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: `docs/09_Execution_Governance/**` except this artifact, public API contract docs, frontend contract docs

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC and contract-boundary expectations are mapped to authoritative required reads.
- [x] Implementation plan is bounded to downstream `E3-S3-T2` scope.
- [x] The note records the current contract gap/boundary without inventing a new public payload field.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E3-S3-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

# E1-S2-T1 Scope Note - Spec + Contract Alignment

## Context

- Issue: `TextBridge-urf.2.2.1` (`E1-S2-T1`)
- Story: `E1-S2` - OpenAPI full + JSON schema bundle drift check
- Sprint: `S1`
- Gate/Risk: `G-01`

## Scope Lock

### In Scope

1. Define subtask execution scope for drift-check foundation.
2. Produce implementation plan for downstream subtask `E1-S2-T2`.
3. Map acceptance criteria and gate expectations to required source documents.

### Out of Scope (Non-goals)

1. No change to `openapi.v2.1.full.yaml` endpoint content.
2. No change to files in `docs/04_API_Contracts/jsonschema/*.json`.
3. No CI wiring implementation in this subtask.
4. No codegen or runtime behavior changes.

## Required Output 1: Subtask Scope Note

This document is the scope note artifact for `E1-S2-T1`.

## Required Output 2: Implementation Plan (for E1-S2-T2)

1. Reuse existing command surfaces:
   - `python scripts/check_docs_consistency.py`
   - `python scripts/validate_jsonschemas.py`
2. Add/adjust CI docs-contract gate wiring so contract-impact PRs fail on drift.
3. Ensure drift evaluation includes these contract anchors:
   - `docs/04_API_Contracts/openapi.v2.1.full.yaml`
   - `docs/04_API_Contracts/jsonschema/*.json`
   - `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md`
4. Produce machine-readable report artifact suitable for PR evidence.
5. Verify no public `/v2/` contract drift before close.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs in subtask scope | `docs/implement_plan.md` | Defines taxonomy and subtask contract enforcement (`E*-S*-T*`). |
| OpenAPI as canonical public boundary | `docs/04_API_Contracts/openapi.v2.1.full.yaml` | Canonical `/v2/` contract surface for drift baseline. |
| JSON schema bundle alignment | `docs/04_API_Contracts/jsonschema/README.md` | Declares schema bundle set and relationship to OpenAPI contract. |
| Contract drift verification recipe | `docs/08_Testing_QA/JSON_Schema_Test_Recipe_V21.md` | Defines local/CI schema validation flow and drift response policy. |
| Cross-doc consistency checklist | `docs/09_Execution_Governance/Contract_Consistency_Checklist_V21.md` | Defines mandatory contract-impact PR consistency checks and pass/fail rule. |

## Verification (Checklist Review)

- [x] AC covered by required outputs and bounded non-goals.
- [x] Gate `G-01` aligned with contract drift and consistency expectations.
- [x] Required reads mapped one-to-one to AC/gate evidence needs.
- [x] Downstream implementation plan prepared without contract content edits.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E1-S2-T1_Scope_Note.md`.
- Issue comment must link this artifact before issue closure.

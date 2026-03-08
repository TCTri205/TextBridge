# E3-S13-T1 Scope Note - Compatibility and Deprecation Headers Boundary

## Context

- Issue: `TextBridge-urf.4.13.1` (`E3-S13-T1`)
- Story: `E3-S13` - Compatibility/deprecation headers for `/v2` evolution
- Sprint: `S3`
- Gate/Risk: `Contract evolution safety`

## Scope Lock

### In Scope

1. Define a strict subtask boundary for compatibility/deprecation headers policy work.
2. Produce an implementation plan for downstream subtask `E3-S13-T2`.
3. Map acceptance criteria, gate intent, and done evidence to authoritative docs.

### Out of Scope (Non-goals)

1. No runtime handler implementation or middleware changes in this subtask.
2. No unrelated API schema refactors outside compatibility/deprecation header policy.
3. No QA dataset generation or test fixture expansion in this subtask.

## Required Output 1: Subtask Scope Note

This file is the scope-note artifact for `E3-S13-T1`.

## Required Output 2: Implementation Plan (for E3-S13-T2)

1. Define canonical header policy for compatibility and deprecation signaling on `/v2` responses.
2. Specify trigger conditions for when compatibility/deprecation headers must be included.
3. Implement header emission in API layer with deterministic behavior across success and error flows.
4. Add integration tests validating header presence/absence and value constraints by contract scenario.
5. Verify header behavior does not break backward-safe client expectations for existing `/v2` consumers.
6. Prepare closure evidence for `E3-S13-T2`: diff summary, integration test output, and issue-linked proof.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs inside subtask boundary | `docs/implement_plan.md` | Defines planned scope and release orchestration context for `E3-S13`. |
| Story-level output, verification, done-evidence, no-touch contract | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source-map row for `E3-S13` including required outputs and verification intent. |
| `/v2` API contract baseline for compatibility-safe behavior | `docs/04_API_Contracts/openapi.v2.1.full.yaml` | Authoritative API contract that downstream header behavior must align with. |
| Migration compatibility and deprecation timing context | `docs/04_API_Contracts/V2_Migration_Notes.md` | Defines migration and deprecation framing for V2.1 evolution decisions. |
| Optional rollout safety and abort framing | `docs/09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md` | Provides optional release safety criteria when introducing compatibility signals. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E3-S13-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: `docs/08_Testing_QA/` datasets and fixtures for this subtask

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC/gate intent mapped to authoritative required reads.
- [x] Implementation plan is bounded to downstream `E3-S13-T2` scope.
- [x] No-touch boundary is preserved.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E3-S13-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

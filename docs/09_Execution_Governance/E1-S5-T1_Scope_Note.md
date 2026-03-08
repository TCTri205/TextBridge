# E1-S5-T1 Scope Note - Release Metadata Convention Boundary

## Context

- Issue: `TextBridge-urf.2.5.1` (`E1-S5-T1`)
- Story: `E1-S5` - Release metadata convention (`build_id`, `commit_sha`, `runtime_profile`)
- Sprint: `S1`
- Gate/Risk: Traceability of RC evidence artifacts

## Scope Lock

### In Scope

1. Define subtask boundary for release metadata convention before implementation.
2. Produce implementation plan for downstream subtask `E1-S5-T2`.
3. Map acceptance criteria, gate intent, and done evidence to authoritative docs.

### Out of Scope (Non-goals)

1. No edits to SLA/gate thresholds or pass/fail policy values.
2. No RC go/no-go decision updates.
3. No CI workflow or runtime behavior changes outside metadata-convention scope.
4. No unrelated docs/index refactors.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E1-S5-T1`.

## Required Output 2: Implementation Plan (for E1-S5-T2)

1. Add a dedicated governance convention document that standardizes required metadata fields for release artifacts: `build_id`, `commit_sha`, `runtime_profile`.
2. Define field semantics, format constraints, and minimum presence rules for all RC gate artifacts.
3. Provide metadata examples aligned with the RC evidence pack structure so artifact owners can apply the convention consistently.
4. Define validation checklist points and map them to `scripts/check_rc_evidence_pack.py` usage expectations for downstream verification.
5. Keep implementation scoped to metadata convention and traceability evidence only.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs in subtask scope | `docs/implement_plan.md` | Declares `E1-S5` objective and sprint plan context for release metadata convention. |
| Story-level required outputs and verification intent | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source map row for `E1-S5` required outputs, verification, and no-touch boundaries. |
| Gate semantics and evidence discipline | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines pass/fail and evidence governance that metadata conventions must support for traceability. |
| RC artifact structure and owner workflow | `docs/09_Execution_Governance/RC_Evidence_Pack_Template.md` | Defines where release metadata must appear across RC artifacts and mandatory checklist rows. |
| Validation entrypoint for RC pack completeness | `scripts/check_rc_evidence_pack.py` | Existing deterministic checker surface used to validate metadata presence/completeness in release artifacts. |

## Verification (Checklist Review)

- [x] Required outputs are represented in this artifact.
- [x] AC/gate expectations are mapped to required authoritative docs.
- [x] Implementation plan is bounded to downstream `E1-S5-T2` scope.
- [x] Non-goals preserve no-touch rule for unrelated SLA/gate threshold changes.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E1-S5-T1_Scope_Note.md`.
- Issue comment should link this artifact before closure.

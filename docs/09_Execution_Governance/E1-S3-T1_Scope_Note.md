# E1-S3-T1 Scope Note - Spec + Contract Alignment

## Context

- Issue: `TextBridge-urf.2.3.1` (`E1-S3-T1`)
- Story: `E1-S3` - CI gate bundle (lint/typecheck/test/contract/docs)
- Sprint: `S1`
- Gate/Risk: `G-01`, `G-02` precondition

## Scope Lock

### In Scope

1. Define subtask boundary for CI gate-bundle alignment before implementation.
2. Produce implementation plan for downstream subtask `E1-S3-T2`.
3. Map acceptance criteria, gate intent, and evidence path to authoritative sources.

### Out of Scope (Non-goals)

1. No CI workflow file edits in this subtask.
2. No branch protection or required-check policy changes.
3. No modifications to product narrative documents.
4. No runtime/lint/typecheck/test toolchain behavior changes.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E1-S3-T1`.

## Required Output 2: Implementation Plan (for E1-S3-T2)

1. Inventory existing check entrypoints and required gate outputs:
   - `python scripts/run_checks.py`
   - `python scripts/check_docs_consistency.py`
2. Wire CI required checks for contract-impact PRs so all lanes are mandatory:
   - lint
   - typecheck
   - tests
   - contract drift/consistency
   - docs consistency
3. Ensure docs/contract consistency remains fail-closed (drift > 0 => failed check).
4. Ensure evidence artifacts are emitted in CI logs/reports for PR review.
5. Keep implementation minimal and scoped to CI/check wiring only.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs in subtask scope | `docs/implement_plan.md` | Defines story/task execution contract, scope lock discipline, and output expectations. |
| CI gate bundle requirement for E1-S3 | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source map for E1-S3 required reads/outputs/verification/no-touch. |
| Gate pass/fail intent and hard-blocker behavior | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines gate semantics, rerun policy, and evidence expectations for G-01/G-02 alignment. |
| Centralized check orchestration surface | `scripts/run_checks.py` | Existing command surface that aggregates docs/contracts/coverage checks and is CI-ready. |
| Docs consistency drift signal/report behavior | `scripts/check_docs_consistency.py` | Defines deterministic docs consistency checks and fail condition (`exit 1` on failed checks). |

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] AC expectations are mapped to required authoritative sources.
- [x] Gate/risk intent (`G-01`, `G-02` precondition) is reflected in plan and mapping.
- [x] Non-goals prevent scope creep into CI policy and product docs.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E1-S3-T1_Scope_Note.md`.
- Issue comment should link this artifact as completion evidence before closure.

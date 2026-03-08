# E1-S4-T1 Scope Note - Security Baseline Boundary

## Context

- Issue: `TextBridge-urf.2.4.1` (`E1-S4-T1`)
- Story: `E1-S4` - Security baseline checks (secret scan, SCA/license)
- Sprint: `S1`
- Gate/Risk: Security baseline

## Scope Lock

### In Scope

1. Define subtask boundary for security-baseline planning before implementation.
2. Produce implementation plan for downstream subtask `E1-S4-T2`.
3. Map acceptance criteria, security gate intent, and done evidence to authoritative docs.

### Out of Scope (Non-goals)

1. No scanner implementation or security policy threshold changes in this subtask.
2. No governance sign-off document edits.
3. No release approval decision updates.
4. No unrelated CI/refactor changes outside security-baseline scope.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E1-S4-T1`.

## Required Output 2: Implementation Plan (for E1-S4-T2)

1. Confirm and document command surfaces for security checks command suite:
   - secret scan command entrypoint
   - SCA/dependency vulnerability command entrypoint
   - license compliance command entrypoint
2. Wire or refine CI execution for the security suite so security-baseline evidence is generated per PR/verification run.
3. Ensure scan outputs are persisted as report artifacts with stable paths for issue/RC evidence.
4. Enforce fail-closed handling for critical findings (critical finding open => gate fail).
5. Add issue evidence pointers that reference report artifacts and critical-finding status.
6. Keep implementation scoped to security-baseline gates only.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs in subtask scope | `docs/implement_plan.md` | Defines E1-S4 objective, acceptance criteria, and expected evidence for security baseline checks. |
| Story-level required outputs and verification mode | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source map for E1-S4 required outputs, verification, and no-touch boundaries. |
| Gate pass/fail and hard-blocker expectations | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines gate policy discipline and release blocker behavior used by security-relevant checks. |
| Security risk priorities and mitigation intent | `docs/07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md` | Captures security risks and release-gate expectations that E1-S4 mitigates (webhook security, log redaction, release safety posture). |
| Dependency baseline for SCA/license planning | `docs/07_Infrastructure_DevOps/Monorepo_Dependency_Matrix.md` | Defines package/runtime dependency baseline used to scope dependency/license scanning surface. |

## Verification (Checklist Review)

- [x] Required outputs are represented in this artifact.
- [x] AC and gate expectations are mapped to required authoritative docs.
- [x] Implementation plan is bounded to downstream `E1-S4-T2` scope.
- [x] Non-goals prevent governance sign-off and out-of-scope CI changes.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E1-S4-T1_Scope_Note.md`.
- Issue comment should attach/link this artifact before closure.

# E4-S7-T1 Scope Note - Content Policy Gate for Prohibited Classes

## Context

- Issue: `TextBridge-urf.5.7.1` (`E4-S7-T1`)
- Story: `E4-S7` - Content policy gate for prohibited classes
- Sprint: `S4`
- Gate/Risk: `Policy compliance`

## Scope Lock

### In Scope

1. Define the subtask boundary and contract baseline for prohibited-class content policy behavior before implementation.
2. Produce an implementation plan for downstream subtask `E4-S7-T2`.
3. Map acceptance criteria, gate intent, verification expectations, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No runtime implementation changes to pipeline policy evaluation, render execution, or API transport behavior in this subtask.
2. No edits to unrelated error/warning taxonomies, benchmark thresholds, or release-governance policy outside story `E4-S7`.
3. No expansion into broader moderation or non-MVP policy categories beyond prohibited-class blocking semantics.
4. No changes to stories outside the Stage 1-4 policy-gating boundary needed to reject prohibited content deterministically.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E4-S7-T1`.

## Required Output 2: Implementation Plan (for `E4-S7-T2`)

1. Implement a deterministic policy-evaluation checkpoint that identifies prohibited content classes before the pipeline proceeds to render-completion semantics.
2. Map every prohibited-class violation to the canonical terminal code `ERROR_CONTENT_POLICY_VIOLATION`, without leaking internal-only provider/runtime details into public-facing semantics.
3. Keep the warning-vs-error boundary strict so prohibited-class outcomes remain terminal errors, not `WARN_*` quality notices.
4. Ensure the policy gate is version-traceable through existing deterministic pipeline/configuration controls so repeated runs with the same input and config produce the same violation outcome.
5. Add focused policy tests covering allowed content, prohibited-class rejects, deterministic repeatability, and stable error-shape semantics for downstream evidence.
6. Prepare downstream evidence for `E4-S7-T2`: touched implementation paths, policy-test output, deterministic assumptions, and any versioning/manifest implications relevant to policy compliance review.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E4-S7` objective, acceptance criteria (`Violation map dung ERROR_CONTENT_POLICY_VIOLATION`), gate/risk (`Policy compliance`), and evidence target (`Policy tests`). |
| Story-level source-map execution contract for this subtask | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Defines S4-S8 execution rules, read-budget discipline, AC-to-read coverage requirements, and mandatory subtask metadata. |
| Pipeline policy-engine role, deterministic warning/error semantics, and terminal stage behavior | `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` | Canonical pipeline spec for the Policy Engine, validator/pipeline stop behavior, and strict terminal-error semantics across stages. |
| Pipeline-level determinism and warning/error separation | `docs/05_AI_Engines/Pipelines.md` | Defines mapping/reliability principles, semantic determinism expectations, and the requirement to keep `WARN_*` vs `ERROR_*` semantics unambiguous. |
| Gate pass/fail policy and downstream verification style | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md`; `docs/08_Testing_QA/Quality_Assurance.md` | Defines evidence/sign-off discipline and the QA expectation that canonical warning/error semantics remain aligned with the registry and deterministic suites. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E4-S7-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: Files outside story scope, unrelated contracts, unrelated governance thresholds, unrelated runtime/QA artifacts

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] Acceptance criteria, gate intent, and evidence expectations map to authoritative required reads.
- [x] Implementation plan is bounded to downstream subtask `E4-S7-T2`.
- [x] No-touch boundary is preserved for unrelated files outside story `E4-S7`.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E4-S7-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

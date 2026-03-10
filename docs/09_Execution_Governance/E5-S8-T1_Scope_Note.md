# E5-S8-T1 Scope Note - Cancel/Abort, Partial-Failure Recovery, and State Reconciliation Baseline

## Context

- Issue: `TextBridge-urf.6.8.1` (`E5-S8-T1`)
- Story: `E5-S8` - Cancel/abort + partial-failure recovery + state reconciliation
- Sprint: `S6`
- Gate/Risk: `Runtime correctness`

## Scope Lock

### In Scope

1. Define the subtask boundary and contract baseline for cancel/abort handling, partial-failure recovery, cleanup guarantees, and terminal state reconciliation before implementation starts.
2. Produce an implementation plan for downstream subtask `E5-S8-T2`.
3. Map acceptance criteria, gate intent, verification expectations, and done evidence to authoritative documents.
4. Record the story-level contract gap that must be resolved by implementation: recovery and dead-letter handling must preserve existing public lifecycle semantics while preventing stale or conflicting terminal outcomes.

### Out of Scope (Non-goals)

1. No runtime implementation changes to worker execution, queue adapters, or frontend interaction flows in this subtask.
2. No new public job or snapshot states beyond the canonical lifecycle already defined for MVP.
3. No changes to retry thresholds, release-gate thresholds, or exception policy outside what is needed to lock the `E5-S8` contract baseline.
4. No expansion into unrelated cache, manifest-integrity, or preview/export mode stories outside `E5-S8`.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E5-S8-T1`.

## Required Output 2: Implementation Plan (for `E5-S8-T2`)

1. Implement cancel/abort-aware recovery so worker-side partial failures always converge to one valid terminal job outcome without creating duplicate or conflicting terminal writes.
2. Enforce cleanup guarantees around the render lifecycle boundary: release or invalidate in-flight ownership safely, prevent stale workers from overwriting newer outcomes, and keep snapshot/document reconciliation atomic with terminal job writes.
3. Keep recovery semantics aligned with the canonical MVP lifecycle: public job states remain `PENDING|RUNNING|COMPLETED|FAILED`, DLQ handling stays internal, and callback-delivery failures remain isolated from render terminal outcome handling.
4. Bound implementation to the `E5-S8` story objective by reconciling partial failures through existing lease/claim-version ownership checks, transactional completion checkpoints, and deterministic retry/dead-letter policy rather than inventing new lifecycle branches.
5. Add focused tests that cover partial-failure cleanup, stale-completion rejection after reclaim/abort, and state reconciliation from worker failure to final persisted outcome.
6. Prepare downstream evidence for `E5-S8-T2`: touched implementation paths, focused recovery test output, and assumptions that `E5-S8-T3` must validate in the recovery/dead-letter evidence pack.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E5-S8` objective, acceptance criteria (`Cleanup guarantees, terminal state reconciliation dung policy`), gate/risk (`Runtime correctness`), and evidence target (`Recovery/dead-letter evidence`). |
| Story-level execution contract for this subtask | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source for required-read budget, mandatory subtask metadata, and the S9-S12 execution rules that require explicit AC/gate/doc coverage before closure. |
| Gate posture and evidence discipline for runtime-correctness work | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Defines pass/fail evidence discipline, blocked/fail semantics, rerun limits, and the rule that retries cannot be used to hide system regressions. |
| Canonical worker recovery, retry, DLQ, and deterministic lifecycle semantics | `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md`; `docs/02_Architecture/MVP_Hardening_Decisions.md` | Establish the MVP hardening baseline for deterministic recovery, dead-letter handling, memory/retry safety, and the requirement to preserve correctness over broader scope expansion. |
| Canonical state reconciliation and ownership boundary for downstream implementation | `docs/02_Architecture/Data_Flow_and_States.md`; `docs/08_Testing_QA/Quality_Assurance.md` | Define the render-job lifecycle, ownership/lease rules, transactional completion checkpoints, DLQ semantics, and the required recovery/race/lease verification posture that `E5-S8-T2/T3` must satisfy. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E5-S8-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: Files outside story scope, unrelated cache-policy stories (`E5-S5`), unrelated manifest-integrity stories (`E5-S6`), unrelated preview/export stories (`E5-S9`), unrelated API/frontend/governance artifacts

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] Acceptance criteria, gate intent, and done evidence map to authoritative required reads.
- [x] Implementation plan is bounded to downstream subtask `E5-S8-T2`.
- [x] No-touch boundary is preserved for unrelated files outside story `E5-S8`.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E5-S8-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

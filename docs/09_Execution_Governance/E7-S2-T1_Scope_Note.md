# E7-S2-T1 Scope Note - Canonical Retry Profile and 8GB Worker Pinning Boundary

## Context

- Issue: `TextBridge-urf.8.2.1` (`E7-S2-T1`)
- Story: `E7-S2` - Canonical retry profile lock + worker profile 8GB pinning
- Sprint: `S10`
- Gate/Risk: `Reliability baseline`

## Scope Lock

### In Scope

1. Define the subtask boundary for canonical retry-policy locking and baseline 8GB worker-profile pinning before runtime implementation starts.
2. Produce an implementation plan for downstream subtask `E7-S2-T2`.
3. Map acceptance criteria, gate intent, sequencing impact, and done evidence to authoritative documents.
4. Record the runtime boundary that downstream work must preserve: retry behavior stays canonical across environments, validation errors never retry, timeout p99 guard remains a stop condition, and near-OOM handling must degrade plus recycle without creating duplicate completion or infinite retry loops.

### Out of Scope (Non-goals)

1. No runtime callback security, redaction, or observability implementation changes in this subtask.
2. No benchmark-threshold changes, release-gate threshold tuning, or launch-authority policy edits.
3. No expansion into unrelated worker stories outside `E7-S2`, including memory/OOM verification story `E5-S7` or other reliability/security stories under `E7-S1`, `E7-S3`, `E7-S4`, and `E7-S5`.
4. No implementation changes to queue consumers, deployment manifests, or config loaders in this subtask.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E7-S2-T1`.

## Required Output 2: Implementation Plan (for `E7-S2-T2`)

1. Publish one canonical retry-profile source that pins environment-independent values for adapter failures, transient failures, near-OOM retries, validation-error no-retry behavior, and timeout p99 stop conditions.
2. Pin the baseline 8GB worker runtime profile so `worker_concurrency = 1`, `queue_prefetch = 1`, and thread-cap settings remain fixed for the release profile instead of drifting by environment.
3. Keep near-OOM handling aligned with deployment and gate policy by enforcing degrade-first behavior, soft circuit breaker pause-consume semantics, graceful recycle after the active job, and ownership fencing against stale completion.
4. Ensure retry policy remains load-safe: no burst-retry amplification, no free-form per-environment overrides, and no relaxation of single-active-job or lease-ownership invariants under queue pressure.
5. Add focused verification artifacts for downstream closure: config audit evidence showing canonical values are consumed by runtime configuration, plus targeted checks that validation errors do not retry and near-OOM retry count is capped at the canonical threshold.
6. Capture handoff evidence for `E7-S2-T2` with touched-path summary, canonical config locations, and the sequencing checkpoint needed by `E5-S7` before memory/OOM suite execution.

## Canonical Runtime Boundary

1. The story-level retry profile is fixed by `docs/implement_plan.md`: adapter failures use `max=3`, `base=500ms`, `jitter +-20%`; transient failures use `max=4`, `base=300ms`, `jitter +-30%`; near-OOM uses `max=2`, `base=1000ms` plus mandatory degrade.
2. Validation errors are terminal and must never enter retry loops.
3. Timeout p99 guard is a retry stop condition, not a reason to keep retrying.
4. Baseline worker profile remains the canonical MVP profile of `2 vCPU / 8GB RAM`, with pinned single-concurrency and prefetch settings.
5. Near-OOM behavior must preserve lifecycle correctness: pause new intake, finish current work via conservative degrade path, then graceful recycle without duplicate completion.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E7-S2` acceptance criteria, canonical retry values, 8GB pinning intent, evidence target (`Config audit`), and the sequencing checkpoint that `E7-S2` must publish before `E5-S7`. |
| Story-level subtask contract, read-budget discipline, and verification/done-evidence rules | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Provides the S9-S12 extension rules that require explicit AC/gate coverage, bounded required reads, and an issue-linked scope-note artifact for T1 closure. |
| Canonical 8GB worker profile, queue pressure rules, soft circuit breaker, and retry/load-safety operating constraints | `docs/07_Infrastructure_DevOps/Deployment.md` | Defines the baseline `2 vCPU / 8GB RAM` profile, pinned `worker_concurrency` and `queue_prefetch`, no burst-retry amplification, and near-OOM breaker/recycle behavior that downstream config work must enforce. |
| Gate posture for reliability and memory-safety verification | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Establishes that retries cannot hide regressions and that `G-10` only passes with near-OOM soft circuit breaker evidence, which constrains how `E7-S2` can encode retry behavior. |
| Launch and operational consequences of retry/capacity drift | `docs/09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md` | Defines hold/rollback triggers for queue backlog, throughput regression, and OOM near-miss spikes, making canonical retry and 8GB pinning a release-safety boundary rather than a tuning convenience. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E7-S2-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: `docs/09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md`, unrelated security/observability stories, and files outside story scope

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] Acceptance criteria, gate intent, sequencing impact, and done evidence map to authoritative documents.
- [x] Implementation plan is bounded to downstream `E7-S2-T2` scope.
- [x] The note locks retry/profile semantics without changing runtime code or release thresholds.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E7-S2-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

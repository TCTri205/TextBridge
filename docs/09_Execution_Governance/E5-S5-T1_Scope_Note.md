# E5-S5-T1 Scope Note - Cache Policy, Workspace Quota, and Isolation Guard Baseline

## Context

- Issue: `TextBridge-urf.6.5.1` (`E5-S5-T1`)
- Story: `E5-S5` - Cache key/version/TTL/eviction + workspace quota + isolation guard
- Sprint: `S5`
- Gate/Risk: `Isolation + determinism`

## Scope Lock

### In Scope

1. Define the subtask boundary and contract baseline for cache key/versioning, TTL, eviction expectations, workspace artifact quota, and workspace isolation guard behavior before implementation.
2. Produce an implementation plan for downstream subtask `E5-S5-T2`.
3. Map acceptance criteria, gate intent, verification expectations, and done evidence to authoritative documents.

### Out of Scope (Non-goals)

1. No runtime implementation changes to Stage 3 or Stage 4 execution in this subtask.
2. No expansion into incremental recompute logic, manifest audit integrity, storage bucket lifecycle/CDN policy, or unrelated API/frontend/governance artifacts outside story `E5-S5`.
3. No benchmark-threshold retuning, release-gate threshold changes, or exception-policy edits outside what is needed to lock the `E5-S5` contract baseline.
4. No broad retention-policy changes outside the cache/quota boundary needed for `E5-S5`.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E5-S5-T1`.

## Required Output 2: Implementation Plan (for `E5-S5-T2`)

1. Implement the canonical artifact-cache key shape so cached preview/export artifacts are versioned by snapshot, block, render mode, quality mode, artifact type, and algorithm/policy version inputs that affect deterministic output.
2. Enforce the canonical TTL baseline from the pipeline contract: preview artifacts keep at least `24h`, export artifacts keep at least `72h`, and cache invalidation must bypass stale artifacts whenever `algo_version` or dependent policy versions change.
3. Add deterministic eviction behavior and workspace quota enforcement so cache writes respect workspace byte quotas, reject or degrade safely before noisy-neighbor impact, and keep telemetry/evidence for eviction and pressure decisions.
4. Bound isolation behavior to the `E5-S5` story objective: prevent cross-workspace cache poisoning by ensuring cache admission, lookup, and quota accounting remain scoped to the owning workspace.
5. Add focused implementation tests for cache isolation, TTL/version invalidation, and workspace quota guard behavior without expanding into storage lifecycle or downstream manifest-audit concerns.
6. Prepare downstream evidence for `E5-S5-T2`: touched implementation paths, focused test outputs, and any assumptions that `E5-S5-T3` verification must validate in the cache isolation suite.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Complete required outputs within subtask scope | `docs/implement_plan.md` | Defines `E5-S5` objective, acceptance criteria (`no cross-workspace cache poisoning`, `preview 24h`, `export 72h`, workspace artifact byte quota), gate/risk (`Isolation + determinism`), and evidence target (`Cache isolation tests`). |
| Story-level execution contract for this subtask | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Canonical source for S4-S8 execution rules, required-read budget, mandatory subtask metadata, and AC-to-read coverage expectations. |
| Canonical cache-key/version, TTL, eviction telemetry, and workspace byte-quota baseline | `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` | Defines the MVP cache key shape, TTL baseline (`24h` preview, `72h` export), invalidation when `algo_version` or policy versions change, `cache_eviction_count` telemetry, and the requirement that cache writes respect workspace byte quotas. |
| MVP hardening boundary for isolation-safe deterministic cache behavior | `docs/02_Architecture/MVP_Hardening_Decisions.md` | Establishes that MVP hardening must protect deterministic semantics, release safety, and drift control without broadening into unrelated post-MVP or non-critical scope. |
| Verification and evidence discipline for isolation-sensitive gate work | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md`; `docs/08_Testing_QA/Quality_Assurance.md` | Define pass/fail evidence discipline and identify deterministic, memory-safety, and release-blocker verification posture that downstream cache isolation tests must follow. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E5-S5-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: Files outside story scope, unrelated incremental-recompute stories (`E5-S4`), unrelated manifest-integrity stories (`E5-S6`), unrelated storage/CDN policy stories (`E7-S7`), unrelated API/frontend/governance artifacts

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] Acceptance criteria, gate intent, and done evidence map to authoritative required reads.
- [x] Implementation plan is bounded to downstream subtask `E5-S5-T2`.
- [x] No-touch boundary is preserved for unrelated files outside story `E5-S5`.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E5-S5-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

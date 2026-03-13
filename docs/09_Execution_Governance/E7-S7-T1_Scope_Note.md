# E7-S7-T1 Scope Note - Storage Lifecycle and CDN/Cache Access Boundary

## Context

- Issue: `TextBridge-urf.8.7.1` (`E7-S7-T1`)
- Story: `E7-S7` - Storage bucket lifecycle + CDN/cache policy setup
- Sprint: `S11`
- Gate/Risk: `Storage safety + release operability`

## Scope Lock

### In Scope

1. Define subtask boundaries for storage class separation, retention, ACL policy, and CDN cache behavior before runtime implementation (`E7-S7-T2`).
2. Produce a bounded implementation plan for downstream runtime work.
3. Map acceptance criteria and verification expectations to authoritative documents.
4. Lock the rollout safety constraints that release operability and preview/export split must preserve:
   - public access uses only intended read profiles,
   - private artifacts are never exposed publicly,
   - cache-control policy aligns with preview/export retention goals,
   - invalidation/purge path is deterministic and observable.

### Out of Scope (Non-goals)

1. No runtime implementation of bucket policies, IAM roles, CDN config, or code-path changes in this task.
2. No dependency on API/runtime changes outside `E7-S7`.
3. No edits to gate thresholds or rollback authority documents.
4. No changes to unrelated stories (`E2`, `E5`, `E8`, etc.) or other infrastructure policy surfaces.

## Required Output 1: Subtask Scope Note

This document is the scope-note artifact for `E7-S7-T1`.

## Required Output 2: Implementation Plan (for `E7-S7-T2`)

1. Define storage class split requirements:
   - input artifacts,
   - output artifacts,
   - preview artifacts,
   - signed/private/public access paths.
2. Define retention windows and lifecycle actions for each class, including purge/rebuild policy and owner/operator cleanup expectations.
3. Define CDN cache-control contract for preview and export artifacts, including header constraints for public TTL, revalidation, and stale/refresh behavior.
4. Define explicit ACL semantics and anti-leak boundary: private artifacts cannot be publicly readable by default; public exposure only through signed channels and documented allowlists.
5. Define purge/invalidation workflow:
   - trigger source,
   - scope of invalidation objects,
   - expected evidence output for audits,
   - fallback behavior when purge calls fail.
6. Define verification evidence required before closure of `E7-S7-T2`:
   - storage policy audit,
   - signed/public access verification,
   - cache-control/invalidation evidence.

## Canonical Runtime Boundary

1. `docs/implement_plan.md` defines `E7-S7` and links `E7-S7` outcomes to release operability evidence (`Storage policy audit + signed/public access verification`) and preview/export behavior.
2. `docs/07_Infrastructure_DevOps/Deployment.md` defines storage and delivery constraints for deployment, including artifact access posture and operational rollout safety under the 8GB profile.
3. `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` provides release-safe requirements for storage/CDN behavior that cannot be silently weakened by task-level implementation.

## Required Output 3: AC -> Document Mapping

| AC / Gate expectation | Source doc(s) | Why this source is authoritative |
| :-- | :-- | :-- |
| Input/output/artifact storage class split | `docs/implement_plan.md` | The story matrix identifies `E7-S7` ownership and the required storage split outcome tied to release operability. |
| Retention, ACL public/private/signed behavior | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | This gate-set is the release-control source for hard safety expectations around access posture and leak risks. |
| CDN cache-control alignment with retention intent | `docs/07_Infrastructure_DevOps/Deployment.md` | Deployment guidance is the authoritative baseline for cache behavior and delivery safety in the environment context. |
| Verification and evidence discipline for signed/public checks | `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md` | Provides the execution contract for issue-level docs, evidence mapping, and scope-bound verification expectations. |

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E7-S7-T1_Scope_Note.md`
- `shared_paths`: `none`
- `no_touch`: `docs/07_Infrastructure_DevOps/Deployment.md`, `docs/09_Execution_Governance/Task_Document_Source_Map_V21.md`, `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md`, and files outside story scope

## Verification (Checklist Review)

- [x] Required outputs are fully represented in this artifact.
- [x] Acceptance criteria and verification expectations are mapped to authoritative docs.
- [x] Implementation plan is bounded to downstream `E7-S7-T2` scope.
- [x] Scope lock preserves storage/CDN boundaries without changing runtime code or policy thresholds.

## Done Evidence

- Scope note artifact created at `docs/09_Execution_Governance/E7-S7-T1_Scope_Note.md`.
- Issue evidence comment should link this artifact before closure.

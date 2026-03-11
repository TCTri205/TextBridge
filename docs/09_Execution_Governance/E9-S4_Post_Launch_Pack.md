# E9-S4 Post-Launch Pack - Dashboard, Ownership Rota, and Postmortem Trigger

## Context

- Issue: `TextBridge-urf.10.4.2` (`E9-S4-T2`)
- Story: `E9-S4` - Post-launch dashboard + ownership rota + postmortem trigger/template
- Sprint: `S12`
- Gate/Risk: `Operational continuity`
- Done evidence target: `Published post-launch pack`

## Scope and Non-goals

### In Scope

1. Define the post-launch dashboard inputs and review rhythm for the `/v2/` launch lane.
2. Publish the ownership rota for launch-stabilization responsibilities and escalation handoff.
3. Publish the postmortem trigger matrix and a reusable template for incident review kickoff.
4. Point downstream launch work to the exact repo-local evidence artifacts that must stay current.

### Out of Scope

1. No live launch, rollback, hold, traffic, or stabilization execution.
2. No new telemetry system, dashboard backend, or alert-threshold changes.
3. No changes to migration timing, gate policy, readiness scoring, or release authority.
4. No expansion into unrelated launch stories outside `E9-S4`.

## Pack Inventory

This story-level pack is made of the following repo-local artifacts:

1. Canonical pack: `docs/09_Execution_Governance/E9-S4_Post_Launch_Pack.md`
2. RC handoff draft: `artifacts/rc/_release_tag_/governance/e9-s4_post_launch_pack.md`
3. Source observability verification: `artifacts/rc/_release_tag_/ops/e7-s5-t3_observability_verification.md`
4. Source observability inventory: `packages/config/src/observability-pack.json`

## Post-Launch Dashboard Definition

### Objective

Keep one bounded launch-lane dashboard view for `/v2/` that combines:

1. Automated alert-backed watch items already defined by the canonical observability pack.
2. Manual red-flag checks for correctness and security rollback triggers that are not reduced to one dashboard metric.
3. A fixed owner/escalation path for each signal so handoff is explicit during canary, ramp-up, full rollout, and 48h stabilization.

### Canonical Sources

1. `packages/config/src/observability-pack.json` is the source of truth for alert-backed signal families and launch-readiness alert names.
2. `artifacts/rc/_release_tag_/ops/e7-s5-t3_observability_verification.md` is the focused evidence note that the alert inventory stays aligned with the canonical observability pack.
3. `docs/09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md` is the source of truth for hold and rollback thresholds plus incident authority.
4. `docs/09_Execution_Governance/MVP_Readiness_Assessment.md` is the source of truth for residual-risk review cadence and mandatory evidence completeness.
5. `docs/04_API_Contracts/V2_Migration_Notes.md` is the source of truth for the `/v2/` rollout boundary and `T+60` / `T+90` migration timing that post-launch handoff must preserve.

### Automated Watchlist

| Signal | Trigger / watch condition | Primary owner | Backup owner | Evidence source | Required response |
| :-- | :-- | :-- | :-- | :-- | :-- |
| Latency regression | `e2e_latency_p95_ms > 15000` in `15` minutes | `AI Lead` | `SRE Lead` | `packages/config/src/observability-pack.json`; `artifacts/rc/_release_tag_/ops/e7-s5-t3_observability_verification.md` | Enter `Hold`, inspect stage hotspot evidence, reassess in `15` minutes |
| Throughput regression | `pages_per_minute < 4.0` in `15` minutes | `SRE Lead` | `Backend Lead` | same as above | Enter `Hold`, reduce intake or pause ramp-up, confirm queue trend |
| Queue drain delay | `queue_depth_growth > 0 and queue_drain_minutes > 15` | `SRE Lead` | `Backend Lead` | same as above | Enter `Hold`, inspect worker lease state and backpressure |
| Failed jobs rate | `failed_jobs_rate > 0.02` in `15` minutes | `SRE Lead` | `QA Lead` | same as above | Triage immediately and record stabilization follow-up |
| Incident burst warning | `sev1_plus_sev2_incidents >= 3` in `60` minutes | `SRE Lead` | `Product Owner` | same as above | Freeze risky changes and start postmortem intake |
| Near-OOM trend | `oom_near_miss_count >= 1` in `15` minutes | `AI Lead` | `SRE Lead` | same as above | Check memory-pressure guardrails before traffic increases |

### Manual Red-Flag Watchlist

The dashboard handoff must also include a manual status panel for launch-stopping conditions that map to immediate rollback semantics:

| Red-flag condition | Source of truth | Primary owner | Backup owner | Required action |
| :-- | :-- | :-- | :-- | :-- |
| `determinism_regression_count > 0` | `docs/08_Testing_QA/Quality_Assurance.md`; `docs/09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md` | `AI Lead` | `QA Lead` | Rollback immediately |
| Public `/v2/` contract mismatch | `docs/09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md`; `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | `API Lead` | `QA Lead` | Rollback immediately |
| Mapping integrity for valid anchors `< 100%` | same as above | `API Lead` | `QA Lead` | Rollback immediately |
| Snapshot-conflict safety failure or silent overwrite | same as above | `Frontend Lead` | `API Lead` | Rollback immediately |
| Webhook signature or replay verification bypass | same as above | `Security Lead` | `API Lead` | Rollback immediately |

### Review Rhythm

1. Canary and ramp-up: review the dashboard at every traffic change checkpoint.
2. Full rollout window: review every `15` minutes until the launch window is declared stable.
3. Stabilization `48h`: review at least once per shift and whenever an automated or manual red-flag condition is crossed.
4. Every review entry must record `commit_sha`, `build_id`, `runtime_profile`, and the evidence link used for the decision.

## Ownership Rota

| Responsibility | Primary role | Backup role | Escalation path | Handoff expectation |
| :-- | :-- | :-- | :-- | :-- |
| Launch continuity coordinator | `SRE Lead` | `Product Owner` | `Product Owner + QA Lead` when launch-governance decision is needed | Maintain dashboard status, current phase, and unresolved holds |
| Contract/correctness triage | `API Lead` | `DBA Lead` | `SRE Lead` for rollout action; `QA Lead` for gate evidence | Attach API traces, invariant evidence, and affected `/v2/` scope |
| Performance/render triage | `AI Lead` | `SRE Lead` | `QA Lead` when benchmark or latency evidence is needed | Attach stage hotspot notes, throughput impact, and memory status |
| Capacity/reliability triage | `SRE Lead` | `Backend Lead` | `Product Owner` if launch phase must change | Attach queue trend, reclaim/lease observations, and hold/rollback decision note |
| Security incident triage | `Security Lead` | `API Lead` | `Product Owner + SRE Lead`; keep Security Lead final authority for emergency actions | Attach evidence without secrets and record approval path |
| Readiness evidence and residual-risk ledger | `QA Lead` | `Product Owner` | `Engineering Lead` for non-blocker exception review | Keep evidence links, sign-off gaps, and open residual risks current |
| Postmortem facilitator | `Product Owner` | `QA Lead` | `SRE Lead` for incident timeline; `Engineering Lead` for follow-up ownership | Open the template, assign note taker, and publish follow-up owners/due dates |

### Shift Handoff Minimum

Every handoff between primary and backup roles must include:

1. Current launch phase (`canary`, `ramp-up`, `full rollout`, or `48h stabilization`).
2. Active alerts or red flags and the last decision taken (`Continue`, `Hold`, or `Rollback`).
3. Pending evidence links, sign-off gaps, and any residual risk already accepted.
4. The next scheduled review time and the named owner responsible for it.

## Postmortem Trigger Matrix

### Trigger Conditions

Start postmortem intake when any of the following occurs:

1. Any launch rollback, regardless of phase.
2. Any `Hold` state that reaches the `15`-minute reassessment point and still lacks a clear exit.
3. Any `Hold` state that crosses the `30`-minute maximum timebox.
4. Any stabilization warning crossing:
   - `sev1_plus_sev2_incidents >= 3` in `60` minutes
   - `failed_jobs_rate > 0.02` in `15` minutes
5. Any queue/capacity threshold crossing that forces traffic freeze:
   - `queue max depth > 40`
   - queue does not drain to `<= 10` within `10` minutes after burst
   - `pages_per_minute < 4.0` in the tracked window
6. Any hard-safety trigger from the manual red-flag watchlist.

### Postmortem Start SLA

1. Rollback or hard-safety trigger: open the template within `2` hours.
2. Hold or stabilization-warning trigger without rollback: open the template within the same working day.
3. The facilitator must assign action owners and due dates before the review record is considered complete.

## Postmortem Template

Copy the following block when starting a launch incident review:

```md
# E9-S4 Launch Postmortem

## Incident Metadata

- incident_id:
- launch_phase:
- trigger_class: `rollback`, `hold`, `stabilization_warning`, or `hard_safety`
- detected_at:
- opened_at:
- facilitator:
- incident_owner:
- primary_roles_involved:

## Trigger Summary

- dashboard_signal_or_red_flag:
- source_artifact:
- threshold_or_condition:
- decision_taken: `Continue`, `Hold`, or `Rollback`

## User and System Impact

- affected `/v2/` scope:
- impact window:
- correctness/security/performance notes:

## Timeline

| Time | Event | Owner | Evidence |
| :-- | :-- | :-- | :-- |
|  |  |  |  |

## Evidence Links

1. Dashboard or alert evidence:
2. Incident ticket / chat thread:
3. Gate or readiness artifact:
4. Rollback or hold note:

## Root-Cause and Contributing Factors

1. Immediate cause:
2. Contributing factors:
3. Why earlier detection did or did not happen:

## Recovery and Follow-up

| Action | Owner | Due date | Status |
| :-- | :-- | :-- | :-- |
|  |  |  |  |

## Residual Risk Declaration

- open risks:
- guardrails in place:
- approver(s):
```

## Evidence and Handoff Targets

Use these exact artifact paths when closing the task or handing off launch support:

1. Canonical pack: `docs/09_Execution_Governance/E9-S4_Post_Launch_Pack.md`
2. RC handoff artifact: `artifacts/rc/_release_tag_/governance/e9-s4_post_launch_pack.md`
3. Source observability verification: `artifacts/rc/_release_tag_/ops/e7-s5-t3_observability_verification.md`
4. Canonical alert inventory: `packages/config/src/observability-pack.json`

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E9-S4_Post_Launch_Pack.md`, `docs/09_Execution_Governance/E9-S4-T2_Verification_Evidence.md`, `artifacts/rc/_release_tag_/governance/e9-s4_post_launch_pack.md`, `scripts/e9_s4_post_launch_pack_invariants.py`, `tests/test_e9_s4_post_launch_pack_invariants.py`
- `shared_paths`: `none`
- `no_touch`: `docs/implement_plan.md`, `docs/04_API_Contracts/V2_Migration_Notes.md`, `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md`, `docs/09_Execution_Governance/MVP_Readiness_Assessment.md`, `docs/09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md`, `packages/config/src/observability-pack.json`, and runtime-owned paths outside this story

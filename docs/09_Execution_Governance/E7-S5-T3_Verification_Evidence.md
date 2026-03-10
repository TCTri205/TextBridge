# E7-S5-T3 Verification Evidence - Observability Pack Launch-Readiness

## Context

- Issue: `TextBridge-urf.8.5.3` (`E7-S5-T3`)
- Story: `E7-S5` - Observability pack + low-cardinality + SLO/SLI alerts (D-008)
- Sprint: `S10`
- Gate/Risk: `Launch readiness`

## Scope

This artifact records focused repo-local verification for the observability pack and launch-readiness alert evidence delivered by `E7-S5-T2`.

Out of scope for this verification artifact:

1. Live dashboard rendering against a deployed telemetry backend.
2. Production authority actions such as rollout hold, rollback, or incident response execution.
3. RC-wide gate closure for `G-08` to `G-12`, which still requires downstream release evidence and human sign-off.

## Verification Commands

### 1. Focused observability invariant validator

- Command: `python scripts/observability_pack_invariants.py`
- Result: `PASS`
- Summary: Canonical story metadata, dashboard inventory, alert config alignment, and low-cardinality policy validated.

Covered behaviors:

1. The canonical observability pack still targets `E7-S5` launch-readiness scope.
2. Dashboard inventory covers API, parse worker, and render worker surfaces.
3. The alert configuration preserves the bounded-label policy and the D-008 plus launch-control thresholds.

### 2. Focused test suite

- Command: `python -m pytest tests/test_observability_pack_invariants.py`
- Result: `PASS`
- Summary: Focused invariant suite passed for config, runtime wiring, and RC alert artifact alignment.

Covered behaviors:

1. The canonical pack exposes latency, error, queue, throughput, and memory signal families.
2. Parse worker, render worker, and API bootstrap code all wire the canonical observability snapshot.
3. The RC alert artifact stays synchronized with the canonical dashboard inventory and alert list.

### 3. Contract and governance spot-check

- Command: `rg -n "E7-S5|D-008|4.0 pages/min|failed_jobs_rate > 0.02|sev1\\+sev2 >= 3|queue|memory|latency" docs/implement_plan.md docs/07_Infrastructure_DevOps/Deployment.md docs/08_Testing_QA/Quality_Assurance.md docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md docs/09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md docs/09_Execution_Governance/RC_Evidence_Pack_Template.md docs/09_Execution_Governance/E7-S5-T1_Scope_Note.md`
- Result: `PASS`

Confirmed source expectations:

1. `docs/implement_plan.md` defines `E7-S5` evidence as `SLO dashboard + alert config`.
2. `docs/07_Infrastructure_DevOps/Deployment.md` and `docs/08_Testing_QA/Quality_Assurance.md` keep latency, queue, throughput, and memory telemetry in the canonical QA/runtime scope.
3. `docs/09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md` and `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` remain the authority for launch thresholds and sign-off semantics; this task does not redefine them.

## Acceptance Mapping

### Required output: SLO dashboard + alert config

Verified in `packages/config/src/observability-pack.json` and `artifacts/rc/_release_tag_/ops/e7-s5-t3_alert_config.json`:

1. Dashboard inventory exists for API latency/error, worker queue/memory, and parse throughput surfaces.
2. Alert rules exist for D-008 early warnings, failed-jobs critical rate, queue drain delay, throughput regression, near-OOM trend, and latency regression.
3. All labels stay inside the bounded low-cardinality policy and exclude request-specific identifiers.

### Verification: Story-specific verification suite

Verified by focused repo-local evidence:

1. `python scripts/observability_pack_invariants.py` validates dashboard and alert artifact alignment.
2. `python -m pytest tests/test_observability_pack_invariants.py` validates config semantics and runtime wiring.

### Done evidence: SLO dashboard + alert config

Verified outcomes:

1. Repo-local SLO dashboard inventory exists in the canonical observability pack.
2. Repo-local RC alert configuration exists and matches the story-level thresholds and bounded-label policy.
3. The evidence remains suitable as launch-readiness draft evidence while final RC and production sign-off stay downstream.

## Evidence Files

1. `packages/config/src/observability-pack.json`
2. `packages/config/src/index.ts`
3. `packages/contracts/src/index.ts`
4. `apps/api/src/main.ts`
5. `services/worker-parse/src/textbridge_worker_parse/main.py`
6. `services/worker-render/src/textbridge_worker_render/main.py`
7. `scripts/observability_pack_invariants.py`
8. `tests/test_observability_pack_invariants.py`
9. `docs/09_Execution_Governance/E7-S5-T3_Verification_Evidence.md`
10. `artifacts/rc/_release_tag_/ops/e7-s5-t3_alert_config.json`
11. `artifacts/rc/_release_tag_/ops/e7-s5-t3_observability_verification.md`

## Residual Limits

1. This verification is repo-local and does not prove live dashboard rendering or alert delivery in a deployed telemetry stack.
2. Final release use still requires RC evidence-pack integration and human sign-off per the gate policy.

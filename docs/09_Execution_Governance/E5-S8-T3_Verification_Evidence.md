# E5-S8-T3 Verification Evidence - Cancel/Abort Recovery and Terminal State Reconciliation

## Context

- Issue: `TextBridge-urf.6.8.3` (`E5-S8-T3`)
- Story: `E5-S8` - Cancel/abort + partial-failure recovery + state reconciliation
- Sprint: `S6`
- Gate/Risk: `Runtime correctness`

## Scope

This artifact verifies the focused repo-local recovery and stale-owner fencing evidence delivered for `E5-S8`.

Out of scope for this verification artifact:

1. Live worker orchestration against a queue, DLQ broker, or persisted runtime services.
2. RC-wide load, benchmark, or memory-capacity execution owned by downstream release evidence work.
3. Contract changes outside the `E5-S8` recovery slice already implemented in `E5-S8-T2`.

## Verification Commands

### 1. Recovery and lease-fencing invariant suite

- Command: `python -m pytest tests/test_lease_fencing_invariants.py`
- Result: `PASS`
- Summary: `13` tests passed.

Covered behaviors:

1. Abort requests mark internal recovery intent without inventing a new public lifecycle state.
2. Recovery failure converges the abort path to one canonical terminal `FAILED` outcome.
3. Cleanup release markers and snapshot/document reconciliation are recorded atomically with recovery failure.
4. Stale owners are rejected after reclaim, including stale recovery writes after ownership rotation.
5. The latest owner can still complete recovery with the current `worker_lease_token` and `claim_version`.

### 2. Focused regression suite for adjacent lifecycle invariants

- Command: `python -m pytest tests/test_render_job_invariants.py tests/test_job_status_invariants.py tests/test_snapshot_lifecycle_invariants.py`
- Result: `PASS`
- Summary: `39` tests passed.

Covered behaviors:

1. Render-job lifecycle invariants still pass after the recovery slice landed.
2. Job-status transitions remain bounded to the canonical public lifecycle.
3. Snapshot lifecycle checks continue to enforce deterministic ownership and terminal reconciliation assumptions used by `E5-S8`.

### 3. Deterministic recovery harness

- Command: `python - < inline recovery harness >`
- Result: `PASS`

Observed payload:

```json
{
  "abortRecovery": {
    "claimAccepted": true,
    "abortAccepted": true,
    "recoveryAccepted": true,
    "terminalStatus": "FAILED",
    "errorCode": "ERROR_RENDER_ABORTED",
    "cleanupReleasedAt": 105,
    "snapshotReconciled": true,
    "documentReconciled": true,
    "leaseExpiresAt": null
  },
  "reclaimFence": {
    "initialClaimVersion": 1,
    "reclaimAccepted": true,
    "reclaimedClaimVersion": 2,
    "reclaimedLeaseToken": "lease-b",
    "staleAccepted": false,
    "staleReason": "stale_owner_rejected",
    "latestAccepted": true,
    "latestErrorCode": "ERROR_ADAPTER_NORMALIZATION_FAILED",
    "latestCleanupReleasedAt": 212,
    "latestSnapshotReconciled": true,
    "latestDocumentReconciled": true
  }
}
```

Assessment:

1. Abort remains an internal recovery signal while the public terminal outcome still converges to `FAILED`.
2. Cleanup release and snapshot/document reconciliation happen in the same accepted recovery write.
3. Reclaim rotates ownership as expected, and the stale owner cannot overwrite the newer recovery outcome.

### 4. Contract/source alignment spot-check

- Command: `rg -n "E5-S8|Cleanup guarantees|terminal state reconciliation|Recovery/dead-letter evidence|Race, Lease, and Idempotency Suite|lease timeout|reaper reclaim|worker cũ không được phép ghi đè trạng thái|public job states remain \`PENDING\\|RUNNING\\|COMPLETED\\|FAILED\`" docs/implement_plan.md docs/08_Testing_QA/Quality_Assurance.md docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md docs/09_Execution_Governance/RC_Evidence_Pack_Template.md docs/05_AI_Engines/Four_Stage_Pipeline_V2.md docs/09_Execution_Governance/E5-S8-T1_Scope_Note.md`
- Result: `PASS`

Confirmed source expectations:

1. `docs/implement_plan.md` defines `E5-S8` with acceptance criteria `Cleanup guarantees, terminal state reconciliation dung policy` and evidence target `Recovery/dead-letter evidence`.
2. `docs/08_Testing_QA/Quality_Assurance.md` requires lease/reaper reclaim behavior where stale workers cannot overwrite state after ownership loss.
3. `docs/09_Execution_Governance/E5-S8-T1_Scope_Note.md` constrains the story to canonical public states, cleanup guarantees, and atomic snapshot/document reconciliation.
4. `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` and `docs/09_Execution_Governance/RC_Evidence_Pack_Template.md` provide the required artifact discipline for recording the focused verification evidence.

## Acceptance Mapping

### Required output: Recovery/dead-letter evidence

Verified in `scripts/lease_fencing_invariants.py` and `tests/test_lease_fencing_invariants.py`:

1. Abort and partial-failure paths converge to one valid `FAILED` terminal state.
2. Cleanup release markers and snapshot/document reconciliation are persisted together with the accepted recovery write.
3. Reclaim fencing prevents stale owners from writing recovery outcomes after ownership rotation.

### Verification: Story-specific verification suite

Verified by focused repo-local evidence:

1. `python -m pytest tests/test_lease_fencing_invariants.py` passes with `13` targeted tests.
2. `python -m pytest tests/test_render_job_invariants.py tests/test_job_status_invariants.py tests/test_snapshot_lifecycle_invariants.py` passes with `39` regression tests.
3. The deterministic harness captures concrete abort/reclaim/recovery payloads consistent with the story contract.

### Done evidence: Recovery/dead-letter evidence

Verified outcomes:

1. Abort requests do not create a new public state and instead feed the internal recovery path.
2. Partial-failure recovery releases cleanup state and reconciles snapshot/document flags before terminalizing the job.
3. Stale owners are rejected after reclaim, so newer recovery outcomes cannot be overwritten by an older lease holder.

## Evidence Files

1. `scripts/lease_fencing_invariants.py`
2. `tests/test_lease_fencing_invariants.py`
3. `tests/test_render_job_invariants.py`
4. `tests/test_job_status_invariants.py`
5. `tests/test_snapshot_lifecycle_invariants.py`
6. `docs/09_Execution_Governance/E5-S8-T3_Verification_Evidence.md`
7. `artifacts/rc/_release_tag_/qa/e5-s8-t3_recovery_verification.md`

## Residual Limits

1. This repo slice does not run a live DLQ transport or end-to-end queue recovery drill.
2. The available compensating evidence is the focused invariant suite, adjacent lifecycle regression suite, deterministic harness payload, and source-alignment confirmation against the required reads.

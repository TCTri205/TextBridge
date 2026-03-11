# E7-S6-T2 Runbook Pack - Backup/Restore Drill and Key Rotation Drill

## Context

- Issue: `TextBridge-urf.8.6.2` (`E7-S6-T2`)
- Story: `E7-S6` - Runbooks + key rotation drill + backup/restore drill
- Sprint: `S11`
- Gate/Risk: `Operational readiness`

## Scope and Non-goals

### In Scope

1. Canonical repo-local runbook for the backup/restore drill.
2. Canonical repo-local runbook for the emergency key rotation drill.
3. Shared incident/rollback checkpoints that preserve rollback-safe execution and evidence capture.
4. Evidence contract that downstream verification can use without redefining gate policy or authority.

### Out of Scope

1. No live environment mutation, real key rotation, restore action, rollback command, or release hold execution.
2. No edits to launch thresholds, gate pass/fail policy, authority matrix, or exception policy.
3. No runtime handler, queue, retry, storage, or deployment manifest changes.
4. No RC-pack closure or human sign-off claim in this task.

## Shared Drill Controls

### Preconditions

1. Release candidate identifier, `commit_sha`, `build_id`, and `runtime_profile` are recorded before any drill starts.
2. Operator and reviewer are explicitly named for the drill session.
3. Security Lead approval is present before any key rotation step is authorized.
4. Backup snapshot or restore source reference is declared and verified before the backup/restore drill starts.
5. Stop conditions and rollback checkpoints are acknowledged by the operator and reviewer.

### Shared Evidence Contract

Each drill execution record must capture:

- `release_tag`
- `commit_sha`
- `build_id`
- `runtime_profile`
- `environment`
- `operator`
- `reviewer`
- `approver`
- `step`
- `result` (`PASS`/`FAIL`/`ABORTED`)
- `notes`
- artifact links for logs, screenshots, or command summaries

### Shared Stop Conditions

Abort the drill immediately when:

1. The environment, target artifact, or authority path does not match the declared preflight metadata.
2. A required approval, evidence pointer, or rollback checkpoint is missing.
3. A restore path, key-version inventory, or health check prerequisite cannot be verified.
4. Any observed behavior would require bypassing documented rollback or security authority rules.

### Shared Rollback-Safe Checkpoints

1. Capture the pre-drill baseline for health, queue pressure, and active incident status before any drill step.
2. Record a named rollback checkpoint before the irreversible part of each drill.
3. After each drill, confirm that the system returns to a documented steady state or that the handoff explicitly records why it did not.
4. Link every drill outcome to an issue comment or RC evidence artifact so later launch-rehearsal work can reuse the terminology unchanged.

## Runbook A - Backup/Restore Drill

### Goal

Prove that backup references, restore sequencing, and post-restore verification remain actionable without violating lifecycle or audit expectations.

### Minimum Flow

`prepare -> verify-backup-source -> declare-restore-target -> execute-restore-drill -> validate-recovery -> capture-evidence -> handoff`

### Step Detail

1. Prepare
   - Record release metadata and drill owners.
   - Confirm the drill target environment is non-production and approved for rehearsal.
2. Verify backup source
   - Confirm the backup snapshot identifier or object reference exists.
   - Confirm the snapshot age and ownership meet the release runbook expectation.
3. Declare restore target
   - State the restore target, expected data scope, and protected invariants to re-check after recovery.
   - Record the rollback checkpoint before the restore action begins.
4. Execute restore drill
   - Run the documented restore procedure for the declared target.
   - Capture command summary or operator notes with timestamps.
5. Validate recovery
   - Re-check service health, lifecycle invariants, and critical API readiness.
   - Confirm no newer terminal outcome is overwritten during the rehearsal path.
6. Capture evidence
   - Link the drill log, recovery observations, and pass/fail decision.
7. Handoff
   - Record the final steady-state confirmation or the unresolved residual risk requiring follow-up.

### Backup/Restore Pass Criteria

1. The declared backup source is traceable and reviewable.
2. Recovery steps complete without breaking documented lifecycle or auditability expectations.
3. Post-restore validation confirms service health and rollback-safe steady state.
4. Evidence is complete enough for downstream RC evidence packaging.

## Runbook B - Emergency Key Rotation Drill

### Goal

Prove that emergency key rotation can be rehearsed with Security Lead approval while preserving the documented split between security authority and SRE-operated rollout handling.

### Minimum Flow

`prepare -> verify-authority -> inventory-active-keys -> stage-rotation-plan -> execute-rotation-drill -> validate-post-rotation -> capture-evidence -> handoff`

### Step Detail

1. Prepare
   - Record release metadata, operator, reviewer, and named Security Lead approver.
   - State the emergency condition category that would justify key rotation.
2. Verify authority
   - Confirm Security Lead approval exists before any rotation step.
   - Confirm the drill does not require production-only authority actions beyond the approved rehearsal scope.
3. Inventory active keys
   - Record the current key version identifiers, protected endpoint scope, and expected consumer impact.
   - Record the rollback checkpoint before the active-key transition.
4. Stage rotation plan
   - State the target key version, activation sequence, and validation plan.
   - Record the fallback path if validation fails.
5. Execute rotation drill
   - Follow the documented rehearsal steps for key activation and endpoint verification.
   - Capture timestamps and operator notes for each transition.
6. Validate post-rotation
   - Confirm the intended endpoint path still validates requests correctly.
   - Confirm audit/log evidence remains available without leaking secret material.
7. Capture evidence
   - Link authority confirmation, key inventory summary, validation results, and final decision.
8. Handoff
   - Record whether the system returned to the documented safe state and whether any follow-up rotation cleanup is required.

### Key Rotation Pass Criteria

1. Security Lead approval is explicitly recorded.
2. The drill preserves human approval authority for security emergency actions.
3. Post-rotation validation confirms the expected endpoint behavior and auditability.
4. Evidence excludes secrets while remaining sufficient for later RC-pack integration.

## Incident and Rollback Checkpoints

1. If any drill enters `FAIL` or `ABORTED`, freeze the current rehearsal path and record the incident class (`Security`, `Reliability`, `Capacity`, or `Correctness`).
2. If the issue maps to a launch-control trigger, hand off to the authority matrix in `Launch_Rollback_and_Abort_Criteria.md` instead of improvising a new path here.
3. If a backup/restore rehearsal leaves the system outside the expected steady state, record the residual impact and require reviewer sign-off before any next drill.
4. If a key rotation rehearsal cannot prove authority or post-rotation validation, do not continue with endpoint-block or production rollback actions in this story.

## Downstream Evidence Handoff

This task prepares the artifacts that `E7-S6-T3` should reuse:

1. Runbook pack: `docs/09_Execution_Governance/E7-S6-T2_Runbook_Pack.md`
2. Drill report template: `docs/09_Execution_Governance/E7-S6-T2_Drill_Report_Template.md`
3. Expected RC evidence targets:
   - `artifacts/rc/<release_tag>/ops/runbook_pack.md`
   - `artifacts/rc/<release_tag>/ops/drill_evidence.md`

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E7-S6-T2_Runbook_Pack.md`, `docs/09_Execution_Governance/E7-S6-T2_Drill_Report_Template.md`, `scripts/e7_s6_runbook_invariants.py`, `tests/test_e7_s6_runbook_invariants.py`
- `shared_paths`: `none`
- `no_touch`: `docs/07_Infrastructure_DevOps/Deployment.md`, `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md`, `docs/09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md`, and runtime-owned paths outside this story

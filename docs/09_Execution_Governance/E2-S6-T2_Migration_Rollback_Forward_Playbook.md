# E2-S6-T2 Migration Rollback/Forward Playbook (Critical Migrations)

## Context

- Issue: `TextBridge-urf.3.6.2` (`E2-S6-T2`)
- Story: `E2-S6` - Migration rollback/forward protocol cho critical migrations
- Gate/Risk: `Release safety`

## Scope and Non-goals

### In Scope

1. Canonical rollback/forward operational flow for critical database migrations.
2. Command-level logging contract for drill execution evidence.
3. Pass/fail criteria and abort controls for staging drill.

### Out of Scope

1. API/FE contract changes.
2. Policy-threshold edits outside release-safety gate.

## Preconditions (Must Pass Before Drill)

1. Staging environment healthy and release window approved.
2. DB backup exists and restore path validated in runbook.
3. Migration target and rollback target are explicitly declared.
4. Owners present: operator + reviewer.
5. Stop conditions acknowledged.

## Canonical Flow

`prepare -> apply-forward -> validate-forward -> rollback-drill -> validate-rollback -> re-forward -> post-check`

### Step 1: Prepare

1. Capture environment metadata: `release_tag`, `commit_sha`, `build_id`, `runtime_profile`.
2. Snapshot baseline checks (connectivity, schema version, key invariants).

### Step 2: Apply Forward Migration

1. Execute forward migration command in staging.
2. Record command, output summary, and exit code.

### Step 3: Validate Forward State

1. Run post-migration integrity checks.
2. Confirm service health checks pass.

### Step 4: Rollback Drill

1. Execute rollback command to previous migration target.
2. Record timing and result.

### Step 5: Validate Rollback State

1. Re-run schema and lifecycle invariants.
2. Confirm app/service health recovery.

### Step 6: Re-forward

1. Re-apply forward migration to return staging to target state.
2. Re-run integrity and health checks.

### Step 7: Post-check and Handoff

1. Summarize pass/fail outcome.
2. Link drill log artifact to issue/evidence pack.

## Command Log Contract

Each log entry must include:

- `timestamp`
- `environment`
- `operator`
- `step`
- `command`
- `result` (`PASS`/`FAIL`)
- `exit_code`
- `notes`

## Pass/Fail Criteria

### Pass

1. Rollback command succeeds on staging.
2. Core schema/lifecycle invariants remain valid after rollback and re-forward.
3. Service health checks recover without unresolved critical alerts.
4. Drill log is complete and linked.

### Fail

1. Rollback fails or leaves schema/lifecycle invariants broken.
2. Health checks remain degraded after allowed recovery window.
3. Evidence log is incomplete for any critical step.

## Abort Controls

1. Abort immediately on destructive mismatch between expected and observed migration target.
2. Abort when integrity checks fail at any checkpoint.
3. Escalate to release authority and record decision path.

## Evidence Artifacts

1. Playbook: `docs/09_Execution_Governance/E2-S6-T2_Migration_Rollback_Forward_Playbook.md`
2. Drill log: `artifacts/rc/_release_tag_/ops/e2-s6-t2_rollback_drill_log.md`

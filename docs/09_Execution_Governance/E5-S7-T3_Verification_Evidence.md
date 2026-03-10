# E5-S7-T3 Verification Evidence - Memory Pressure, OOM-Safe Retry, and Dead-Letter

## Context

- Issue: `TextBridge-urf.6.7.3` (`E5-S7-T3`)
- Story: `E5-S7` - Memory pressure degrade + OOM-safe retry + dead-letter
- Sprint: `S6`
- Gate/Risk: `G-10`

## Scope

This artifact records focused repo-local verification for the memory-pressure and OOM-safe retry slice implemented for `E5-S7`.

Out of scope for this verification artifact:

1. Live queue, broker, or DLQ orchestration against deployed runtime services.
2. Full release-candidate benchmark execution on the final 8GB environment.
3. Downstream stress and soak evidence owned by `E8-S2` and `E8-S4`.

## Verification Commands

### 1. Memory pressure and retry-profile suite

- Command: `python -m pytest tests/test_render_worker_memory_pressure.py tests/test_runtime_retry_profile_config.py`
- Result: `PASS`
- Summary: `8` tests passed.

Covered behaviors:

1. Near-OOM retries exactly once, then converges to a terminal failure with internal dead-letter handling on retry exhaustion.
2. Validation errors remain non-retryable even under pressure.
3. Timeout p99 guard remains a retry stop condition.
4. The canonical 8GB runtime profile locks `worker_concurrency=1`, `queue_prefetch=1`, and `nearOom.maxAttempts=2`.

### 2. Adjacent lifecycle regression suite

- Command: `python -m pytest tests/test_render_job_invariants.py tests/test_job_status_invariants.py`
- Result: `PASS`
- Summary: `27` tests passed.

Covered behaviors:

1. Public lifecycle remains bounded to canonical states while memory-safety logic is active.
2. Job-status payload rules still hold after the near-OOM/dead-letter path lands.
3. The verification slice does not regress adjacent render-job invariants relied on by story closure.

### 3. Deterministic retry-decision harness

- Command: `python - < inline retry-decision harness >`
- Result: `PASS`

Observed payload:

```json
{
  "nearOomAttempt1": {
    "action": "retry",
    "failure_kind": "near_oom",
    "attempt_count": 1,
    "max_attempts": 2,
    "next_delay_ms": 1000,
    "degrade_mode": "conservative",
    "pause_new_intake": true,
    "graceful_recycle_after_active_job": true,
    "job_terminal_status": "RUNNING",
    "dead_letter_internal": false,
    "public_lifecycle_state": "RUNNING"
  },
  "oomAttempt2": {
    "action": "fail",
    "failure_kind": "near_oom",
    "attempt_count": 2,
    "max_attempts": 2,
    "next_delay_ms": null,
    "degrade_mode": "conservative",
    "pause_new_intake": true,
    "graceful_recycle_after_active_job": true,
    "job_terminal_status": "FAILED",
    "dead_letter_internal": true,
    "public_lifecycle_state": "FAILED"
  },
  "timeoutGuard": {
    "action": "fail",
    "failure_kind": "adapter_failure",
    "attempt_count": 1,
    "max_attempts": 0,
    "next_delay_ms": null,
    "degrade_mode": "standard",
    "pause_new_intake": true,
    "graceful_recycle_after_active_job": true,
    "job_terminal_status": "FAILED",
    "dead_letter_internal": false,
    "public_lifecycle_state": "FAILED"
  }
}
```

Assessment:

1. Near-OOM handling switches to deterministic conservative degrade mode and pauses new intake.
2. Retry exhaustion stops at the locked budget and dead-letters internally without inventing a new public state.
3. Timeout guard still terminates retries immediately when the p99 stop condition is hit.

### 4. Contract/source alignment spot-check

- Command: `rg -n "E5-S7|Khong retry loop vo han khi near-OOM/OOM|Memory pressure/OOM safety suite|soft circuit breaker|pause-consume|graceful recycle|Memory pressure report|OOM infinite retry count|G-10" docs/implement_plan.md docs/08_Testing_QA/Quality_Assurance.md docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md docs/09_Execution_Governance/RC_Evidence_Pack_Template.md docs/05_AI_Engines/Four_Stage_Pipeline_V2.md docs/09_Execution_Governance/E5-S7-T1_Scope_Note.md`
- Result: `PASS`

Confirmed source expectations:

1. `docs/implement_plan.md` defines `E5-S7` with AC `Khong retry loop vo han khi near-OOM/OOM` and gate `G-10`.
2. `docs/08_Testing_QA/Quality_Assurance.md` requires the Memory Pressure/OOM Safety Suite and the near-OOM soft circuit breaker behavior.
3. `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` sets `OOM infinite retry count` to `0` and requires pause-consume plus graceful recycle evidence for `G-10`.
4. `docs/09_Execution_Governance/RC_Evidence_Pack_Template.md` still expects the downstream RC artifact `artifacts/rc/<release_tag>/qa/memory_pressure_report.md`.

## Acceptance Mapping

### Required output: Memory/OOM suite

Verified in `tests/test_render_worker_memory_pressure.py` and `tests/test_runtime_retry_profile_config.py`:

1. Near-OOM/OOM flow uses deterministic degrade and bounded retry budget.
2. Internal dead-letter handling only appears after retry exhaustion.
3. The canonical runtime profile remains aligned with the 8GB memory-safety contract.

### Verification: Memory pressure/OOM suite

Verified by focused repo-local evidence:

1. `python -m pytest tests/test_render_worker_memory_pressure.py tests/test_runtime_retry_profile_config.py` passes with `8` targeted tests.
2. `python -m pytest tests/test_render_job_invariants.py tests/test_job_status_invariants.py` passes with `27` regression tests.
3. The deterministic harness captures concrete retry/dead-letter decisions consistent with the story contract.

### Done evidence: Memory/OOM suite

Verified outcomes:

1. No infinite near-OOM/OOM retry loop is observed in the focused suite.
2. The soft circuit breaker behavior is visible in both tests and harness output: pause intake and graceful recycle remain enabled.
3. Public lifecycle exposure remains `RUNNING` or `FAILED`; dead-letter handling stays internal.

## Evidence Files

1. `services/worker-render/src/textbridge_worker_render/main.py`
2. `packages/config/src/canonical-runtime-profile.json`
3. `tests/test_render_worker_memory_pressure.py`
4. `tests/test_runtime_retry_profile_config.py`
5. `tests/test_render_job_invariants.py`
6. `tests/test_job_status_invariants.py`
7. `docs/09_Execution_Governance/E5-S7-T3_Verification_Evidence.md`
8. `artifacts/rc/_release_tag_/qa/e5-s7-t3_memory_pressure_verification.md`

## Residual Limits

1. This repo-local slice does not execute a live broker/DLQ or true process-level OOM kill scenario.
2. The RC-wide `memory_pressure_report.md` required for final `G-10` signoff remains a downstream release artifact rather than a leaf-task deliverable here.

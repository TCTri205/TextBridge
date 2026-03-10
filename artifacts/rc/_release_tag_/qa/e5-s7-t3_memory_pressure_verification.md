# E5-S7-T3 Memory Pressure Verification

## Summary

- Story: `E5-S7`
- Issue: `TextBridge-urf.6.7.3`
- Gate: `G-10`
- Result: `PASS` for focused repo-local verification

## Commands

1. `python -m pytest tests/test_render_worker_memory_pressure.py tests/test_runtime_retry_profile_config.py`
2. `python -m pytest tests/test_render_job_invariants.py tests/test_job_status_invariants.py`
3. `python - < inline retry-decision harness >`

## Key Evidence

1. Near-OOM retries are bounded by `nearOom.maxAttempts=2`; no infinite retry loop is observed.
2. Soft circuit breaker behavior remains enabled under near-OOM: `pause_new_intake=true` and `graceful_recycle_after_active_job=true`.
3. Retry exhaustion converges to internal dead-letter handling while public lifecycle remains canonical.

## Follow-on RC Work

1. Populate `artifacts/rc/_release_tag_/qa/memory_pressure_report.md` during RC execution with final release metadata and environment-specific measurements.
2. Add downstream stress/soak evidence from `E8-S2` and `E8-S4` before final `G-10` signoff.

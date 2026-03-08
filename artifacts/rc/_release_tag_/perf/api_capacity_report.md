# API Capacity Report

- Release tag:
- commit_sha:
- build_id:
- runtime_profile:
- Dataset version:
- Prepared by:
- Approved by:

## Capacity checks

- Throughput (pages/min):
- Queue max depth:
- Queue drain time:
- Duplicate active jobs/document: 0 (contention harness: 32 concurrent submits, 1 active job)
- effective_capacity:
- stability_index:
- Gate outcome (`G-05`, `G-09` capacity part):
  - `G-05` (single active render job): Pass on focused contention suite
  - Evidence commands:
    - `python tests/test_render_job_invariants.py` -> OK (8 tests)
    - `python -c "...InMemoryRenderJobStore contention harness..."` -> `duplicate_active_jobs_for_d1 = 0`
  - `G-09` capacity part: Not evaluated in this subtask (requires RC-scale workload >= 200 pages)

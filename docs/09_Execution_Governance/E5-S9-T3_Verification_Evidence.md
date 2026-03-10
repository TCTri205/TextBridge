# E5-S9-T3 Verification Evidence - Preview/Export Mode Split

## Context

- Issue: `TextBridge-urf.6.9.3` (`E5-S9-T3`)
- Story: `E5-S9` - Preview/Export mode split (latency-first vs quality-first)
- Sprint: `S6`
- Gate/Risk: `Performance + product promise`

## Scope

This artifact verifies the focused preview/export mode split helpers and evidence delivered for `E5-S9`.

Out of scope for this verification artifact:

1. Full RC golden-set execution across both MVP domains.
2. Live worker/runtime stage latency, throughput, or queue-depth measurements on the CPU 8GB baseline.
3. Unrelated API/frontend/export-download scopes blocked on downstream stories.

## Verification Commands

### 1. Preview/export invariant suite

- Command: `python -m pytest tests/test_render_job_invariants.py`
- Result: `PASS`
- Summary: `20` tests passed.

Covered behaviors:

1. `preview` mode resolves to the canonical `latency_first` execution profile with `balanced` quality and `stage4-preview` artifacts.
2. `export` mode resolves to the canonical `quality_first` execution profile with `high` quality and `stage4-render` artifacts.
3. Idempotency scope remains mode-aware, so a completed preview job does not incorrectly reuse an export-mode request.
4. Semantic parity comparison normalizes warning ordering and fails fast on fallback drift.
5. Existing single-active-job and guardrail reject-path behaviors remain covered.

### 2. Mode comparison benchmark + semantic diff harness

- Command: `python scripts/e5_s9_mode_split_verification.py --iterations 10000`
- Result: `PASS`

Observed benchmark payload:

```json
{
  "preview": {
    "median_of_run_p95_us": 16.1
  },
  "export": {
    "median_of_run_p95_us": 11.1
  },
  "comparison": {
    "metric": "median_of_run_p95_us",
    "preview_us": 16.1,
    "export_us": 11.1,
    "delta_us": -5.0,
    "delta_pct": -31.056
  }
}
```

Observed semantic diff payload:

```json
{
  "match_case": {
    "status": "match",
    "mismatch_fields": []
  },
  "mismatch_case": {
    "status": "mismatch",
    "mismatch_fields": [
      "fallback_decision"
    ]
  }
}
```

Assessment:

1. The helper-level submit path stays within the same microbenchmark order of magnitude for preview and export mode, but this repo-local timing is noisy and is not valid evidence for RC-stage `G-08`/`G-09` thresholds.
2. Semantic parity remains stable when only warning order differs.
3. Fallback decision drift is still detected as a semantic regression, which protects the story's "do not break semantic determinism" requirement.

### 3. Contract/source alignment spot-check

- Command: `rg -n "E5-S9|Mode comparison benchmark|semantic diff report|determinism_regression_count|Stage budgets|E2E p95|preview mode|export mode|latency-first|quality-first" docs/implement_plan.md docs/08_Testing_QA/Quality_Assurance.md docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md docs/09_Execution_Governance/RC_Evidence_Pack_Template.md docs/05_AI_Engines/Four_Stage_Pipeline_V2.md`
- Result: `PASS`

Confirmed source expectations:

1. `docs/implement_plan.md` maps `E5-S9` evidence to a mode comparison benchmark plus semantic diff report.
2. `docs/08_Testing_QA/Quality_Assurance.md` defines the semantic determinism requirement and the release-blocking `determinism_regression_count = 0` expectation.
3. `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` defines the canonical preview/export split as latency-first vs quality-first while keeping semantic output stable.
4. `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` and `docs/09_Execution_Governance/RC_Evidence_Pack_Template.md` confirm `G-07`, `G-08`, and `G-09` require benchmark and determinism evidence, while this repo-local slice is compensating evidence rather than a full RC run.

## Acceptance Mapping

### Required output: Mode comparison benchmark + semantic diff report

Verified in `scripts/e5_s9_mode_split_verification.py` and the generated RC draft artifacts:

1. The harness emits a repeatable three-run benchmark comparison for preview vs export submit-path helpers.
2. The harness emits both a semantic match case and a semantic mismatch case, making parity and regression conditions explicit.
3. The evidence stays scoped to the `E5-S9` contract layer without inventing unavailable full-runtime measurements.

### Verification: Story-specific verification suite

Verified by focused repo-local evidence:

1. `python -m pytest tests/test_render_job_invariants.py` passes with `20` targeted tests.
2. `python scripts/e5_s9_mode_split_verification.py --iterations 10000` emits benchmark and semantic diff output anchored to the current helper implementation.

### Done evidence: Mode comparison benchmark + semantic diff report

Verified outcomes:

1. Preview/export profile resolution remains explicit and deterministic.
2. Export mode does not silently change semantic outputs when only warning ordering differs.
3. Fallback drift is reported as a semantic mismatch.
4. Repo-local benchmark evidence exists, but full `G-08`/`G-09` sign-off still requires RC benchmark execution on the CPU 8GB baseline.

## Evidence Files

1. `scripts/render_job_invariants.py`
2. `scripts/e5_s9_mode_split_verification.py`
3. `tests/test_render_job_invariants.py`
4. `docs/09_Execution_Governance/E5-S9-T3_Verification_Evidence.md`
5. `artifacts/rc/_release_tag_/perf/e5-s9-t3_mode_comparison_benchmark.md`
6. `artifacts/rc/_release_tag_/ai/e5-s9-t3_semantic_diff_report.md`

## Residual Limits

1. This repo slice does not execute the required RC-scale benchmark workload (`>= 200` pages, `2` domains) for release-signoff `G-09`.
2. The available evidence is focused on the contract-layer helper implementation and deterministic semantic comparison, not live worker stage timings on the 8GB baseline.

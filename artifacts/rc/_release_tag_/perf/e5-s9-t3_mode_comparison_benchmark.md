# E5-S9-T3 Mode Comparison Benchmark

- issue_id: `TextBridge-urf.6.9.3`
- story_ref: `E5-S9`
- release_tag: `_release_tag_`
- environment: `local-contract-validation`
- timestamp: `2026-03-10T13:15:15.1034676+07:00`
- operator: `Codex`
- commit_sha: `69410f1`

## Benchmark Target

Compare the helper-level `evaluate_render_submit(..., delivery_mode=<mode>)` path for:

1. `preview` -> latency-first profile
2. `export` -> quality-first profile

Run policy:

1. `3` runs
2. `10000` iterations per run
3. Metric reported: median of per-run `p95` microseconds

## Observed Results

```json
{
  "preview": {
    "delivery_mode": "preview",
    "iterations_per_run": 10000,
    "runs": 3,
    "run_summaries": [
      {
        "median_us": 6.0,
        "p95_us": 19.8,
        "min_us": 3.4,
        "max_us": 722.8
      },
      {
        "median_us": 5.7,
        "p95_us": 15.6,
        "min_us": 3.4,
        "max_us": 975.0
      },
      {
        "median_us": 5.4,
        "p95_us": 16.1,
        "min_us": 3.4,
        "max_us": 758.4
      }
    ],
    "median_of_run_medians_us": 5.7,
    "median_of_run_p95_us": 16.1
  },
  "export": {
    "delivery_mode": "export",
    "iterations_per_run": 10000,
    "runs": 3,
    "run_summaries": [
      {
        "median_us": 6.3,
        "p95_us": 11.1,
        "min_us": 3.3,
        "max_us": 1213.7
      },
      {
        "median_us": 6.2,
        "p95_us": 8.7,
        "min_us": 3.3,
        "max_us": 642.0
      },
      {
        "median_us": 5.3,
        "p95_us": 12.1,
        "min_us": 3.3,
        "max_us": 597.7
      }
    ],
    "median_of_run_medians_us": 6.2,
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

## Assessment

1. This is compensating evidence for the repo-local contract layer, not a full `G-08` or `G-09` RC benchmark.
2. The benchmark exists to prove the preview/export split is implemented and measurable in the current helper slice.
3. Run-to-run variance remains high enough that these numbers must not be treated as release-threshold evidence.

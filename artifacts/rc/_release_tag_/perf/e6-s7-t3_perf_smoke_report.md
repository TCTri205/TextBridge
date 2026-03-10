# E6-S7-T3 Perf Smoke Report

- Story: `E6-S7`
- Issue: `TextBridge-urf.7.7.3`
- Verification command: `python scripts/e6_s7_perf_smoke.py --iterations 20000`
- Scope: repo-local helper-path perf smoke for large-document virtualization

## Observed results

| Scenario | Mode | Prefetch radius | Window | Loaded range | Prefetch behavior | Median (us) | p95 (us) | Max (us) |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| `standard_neighbor_prefetch` | `standard` | `1` | `7-9` | `7-9` | `viewport_plus_neighbors` | `5.1` | `7.6` | `2024.5` |
| `degraded_viewport_only` | `degraded` | `0` | `8-8` | `8-8` | `viewport_only` | `5.3` | `7.7` | `1599.6` |
| `background_tab_viewport_only` | `standard` | `0` | `8-8` | `8-8` | `viewport_only` | `5.0` | `7.8` | `3761.6` |
| `edge_clamp` | `standard` | `1` | `0-1` | `0-1` | `viewport_plus_neighbors` | `5.4` | `9.1` | `1283.8` |

## Scenarios exercised

1. `standard_neighbor_prefetch`
2. `degraded_viewport_only`
3. `background_tab_viewport_only`
4. `edge_clamp`

## Interpretation

1. Treat this artifact as repo-local smoke evidence for the FE helper slice, not as final RC benchmark sign-off.
2. A valid run must preserve canonical `pageStart`/`pageEnd`/`loadedPageRange` synchronization across all scenarios.
3. Any semantic drift in degraded mode or background-tab throttling is a failure even if the microbenchmark is fast.

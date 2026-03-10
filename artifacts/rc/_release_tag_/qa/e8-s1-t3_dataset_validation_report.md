# E8-S1-T3 Dataset Validation Report

## Dataset Manifest

- Path: `packages/config/src/golden-set-mvp.json`
- Manifest version: `e8-s1-mvp-2026-03-10`
- Generated at: `2026-03-10`

## Validation Summary

- Ready: `true`
- Required domain count: `2`
- Minimum page count: `40`
- Boundary fixture count: `10`

## Domain Inventory

| Domain | Required pages | Actual pages | Collected at | Age days | Status |
| :-- | --: | --: | :-- | --: | :-- |
| `UI` | 20 | 20 | `2026-02-20` | 18 | `PASS` |
| `MANGA` | 20 | 20 | `2026-02-22` | 16 | `PASS` |

## Integrity Checks

| Check | Result | Notes |
| :-- | :-- | :-- |
| Label drift | `PASS` | No label mismatch or wrong page-id prefix detected. |
| Domain balance | `PASS` | Both required domains meet exact page-count minimums. |
| Freshness | `PASS` | All domains are within `maxAgeDays=90`. |
| Boundary fixtures | `PASS` | `10` fixtures present, including lower-band, upper-band, and overflow-fit coverage. |

## Boundary Fixture Coverage

- Lower threshold fixtures: `ui-stage3-low-01`, `ui-stage3-low-02`, `manga-stage3-low-01`, `manga-stage3-low-02`
- Upper threshold fixtures: `ui-stage3-high-01`, `ui-stage3-high-02`, `manga-stage3-high-01`, `manga-stage3-high-02`
- Overflow-fit fixtures: `ui-overflow-fit-01`, `manga-overflow-fit-01`

## Verification Commands

1. `python -m pytest tests/test_golden_set_mvp.py tests/test_runtime_substrate_baseline.py`
2. `python scripts/golden_set_mvp.py`

## Scope Note

This report validates the `E8-S1` MVP semantic baseline only. It does not claim RC-scale Tier-1 completion or `G-09` capacity readiness, which still requires an expanded `>= 200` page workload.

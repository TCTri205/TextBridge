# E6-S7-T3 Verification Evidence - Large-Document Virtualization Perf Smoke

## Context

- Issue: `TextBridge-urf.7.7.3` (`E6-S7-T3`)
- Story: `E6-S7` - Large-document virtualization + local-8GB perf guardrail
- Sprint: `S6`
- Gate/Risk: `FE performance`

## Scope

This artifact records focused repo-local verification for the large-document virtualization shell delivered in `E6-S7-T2`.

Out of scope for this verification artifact:

1. Browser-level route timings on a full deployed local-8GB environment.
2. RC-scale `G-08`/`G-09` benchmark execution across `>= 200` pages and `2` domains.
3. Unrelated FE stories such as conflict handling, auth/dashboard flows, or worker runtime tuning.

## Verification Commands

### 1. Focused frontend invariant suite

- Command: `python -m pytest tests/test_large_document_virtualization_invariants.py tests/test_web_editor_safety_shell.py`
- Result: `PASS`
- Summary: `7` tests passed.

Covered behaviors:

1. Standard mode keeps canonical neighbor-page prefetch and mirrors `loadedPageRange`.
2. Degraded mode collapses the fetch window to the viewport page once the large-document threshold is crossed.
3. Background-tab behavior also falls back to viewport-only prefetch without changing canonical FE semantics.
4. The web route still mounts both the editor safety shell and the large-document virtualization shell.

### 2. Repo-local perf smoke harness

- Command: `python scripts/e6_s7_perf_smoke.py --iterations 20000`
- Result: `PASS`

Observed benchmark payload:

```json
{
  "story": "E6-S7",
  "issue": "TextBridge-urf.7.7.3",
  "iterations": 20000,
  "results": [
    {
      "scenario": "standard_neighbor_prefetch",
      "iterations": 20000,
      "observation": {
        "mode": "standard",
        "prefetch_radius": 1,
        "window": {
          "page_start": 7,
          "page_end": 9
        },
        "loaded_page_range": {
          "from": 7,
          "to": 9
        },
        "prefetch_behavior": "viewport_plus_neighbors"
      },
      "metrics_us": {
        "min": 2.5,
        "median": 5.1,
        "p95": 7.6,
        "max": 2024.5
      }
    },
    {
      "scenario": "degraded_viewport_only",
      "iterations": 20000,
      "observation": {
        "mode": "degraded",
        "prefetch_radius": 0,
        "window": {
          "page_start": 8,
          "page_end": 8
        },
        "loaded_page_range": {
          "from": 8,
          "to": 8
        },
        "prefetch_behavior": "viewport_only"
      },
      "metrics_us": {
        "min": 2.5,
        "median": 5.3,
        "p95": 7.7,
        "max": 1599.6
      }
    },
    {
      "scenario": "background_tab_viewport_only",
      "iterations": 20000,
      "observation": {
        "mode": "standard",
        "prefetch_radius": 0,
        "window": {
          "page_start": 8,
          "page_end": 8
        },
        "loaded_page_range": {
          "from": 8,
          "to": 8
        },
        "prefetch_behavior": "viewport_only"
      },
      "metrics_us": {
        "min": 2.5,
        "median": 5.0,
        "p95": 7.8,
        "max": 3761.6
      }
    },
    {
      "scenario": "edge_clamp",
      "iterations": 20000,
      "observation": {
        "mode": "standard",
        "prefetch_radius": 1,
        "window": {
          "page_start": 0,
          "page_end": 1
        },
        "loaded_page_range": {
          "from": 0,
          "to": 1
        },
        "prefetch_behavior": "viewport_plus_neighbors"
      },
      "metrics_us": {
        "min": 2.4,
        "median": 5.4,
        "p95": 9.1,
        "max": 1283.8
      }
    }
  ]
}
```

Assessment:

1. The page-window and degraded-mode helper path stays in the microsecond range in this repo-local harness, which is suitable as smoke evidence for the implementation slice.
2. The observed payload confirms the canonical FE contract remains intact while perf work is active: `pageStart`, `pageEnd`, and `loadedPageRange` stay synchronized.
3. This harness is compensating evidence only; it does not replace browser/runtime RC benchmark evidence on the local-8GB baseline.

### 3. Contract/source alignment spot-check

- Command: `rg -n "E6-S7|Editor route dat perf smoke baseline|perf smoke|loadedPageRange|page-window|virtualization|8GB" docs/implement_plan.md docs/08_Testing_QA/Quality_Assurance.md docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md docs/09_Execution_Governance/RC_Evidence_Pack_Template.md docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md docs/06_Frontend_Design/Component_Architecture.md docs/09_Execution_Governance/E6-S7-T1_Scope_Note.md`
- Result: `PASS`

Confirmed source expectations:

1. `docs/implement_plan.md` defines `E6-S7` with AC `Editor route dat perf smoke baseline` and evidence target `Perf smoke report`.
2. `docs/08_Testing_QA/Quality_Assurance.md` and `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` keep the 8GB perf and gate policy authoritative, so this task cannot redefine release thresholds.
3. `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md`, `docs/06_Frontend_Design/Component_Architecture.md`, and `docs/09_Execution_Governance/E6-S7-T1_Scope_Note.md` align on page-window fetching, `loadedPageRange`, virtualization, and degraded-mode behavior.

## Acceptance Mapping

### Required output: Perf smoke report

Verified in `scripts/e6_s7_perf_smoke.py` and the RC draft perf artifact:

1. The harness emits repeatable measurements for the canonical page-window and degraded-mode helper path.
2. The emitted observation captures the synchronized `pageStart`/`pageEnd`/`loadedPageRange` state expected by the FE contract.
3. The evidence stays scoped to the `E6-S7` implementation slice without inventing unavailable browser-level metrics.

### Verification: Story-specific verification suite

Verified by focused repo-local evidence:

1. `python -m pytest tests/test_large_document_virtualization_invariants.py tests/test_web_editor_safety_shell.py` passes with `7` targeted tests.
2. `python scripts/e6_s7_perf_smoke.py --iterations 20000` emits a deterministic perf-smoke payload for the current helper implementation.

### Done evidence: Perf smoke report

Verified outcomes:

1. Large-document page-window derivation remains deterministic and contract-safe.
2. Degraded mode and background-tab throttling reduce prefetch scope instead of altering correctness semantics.
3. Repo-local perf smoke evidence exists for the implemented FE helper path, while full RC/browser 8GB benchmark sign-off remains downstream work.

## Evidence Files

1. `apps/web/app/page.tsx`
2. `packages/contracts/src/index.ts`
3. `packages/ui/src/index.tsx`
4. `scripts/large_document_virtualization_invariants.py`
5. `scripts/e6_s7_perf_smoke.py`
6. `tests/test_large_document_virtualization_invariants.py`
7. `tests/test_web_editor_safety_shell.py`
8. `docs/09_Execution_Governance/E6-S7-T3_Verification_Evidence.md`
9. `artifacts/rc/_release_tag_/perf/e6-s7-t3_perf_smoke_report.md`

## Residual Limits

1. This repo-local slice does not measure end-to-end browser rendering or bundle/paint timings on a real 8GB workstation.
2. Final `G-08`/`G-09` sign-off still requires the downstream RC benchmark artifacts referenced in the evidence-pack template.

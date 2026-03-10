# E8-S1-T3 Verification Evidence - Golden-Set MVP Minimum

## Context

- Issue: `TextBridge-urf.9.1.3` (`E8-S1-T3`)
- Story: `E8-S1` - Golden-set MVP minimum (`UI 20`, `MANGA 20`, boundary fixtures)
- Sprint: `S7`
- Gate/Risk: `QA baseline`

## Scope

This artifact verifies the dataset manifest and focused validation evidence delivered for `E8-S1`.

Out of scope:

1. Full Tier-1 release execution across the entire RC evidence pack.
2. Capacity or end-to-end release-gate evidence for `G-09`, which still requires an expanded `>= 200` page workload.
3. Runtime implementation changes outside the existing manifest and validator substrate delivered by `E8-S1-T2`.

## Verification Commands

### 1. Golden-set MVP focused test suite

- Command: `python -m pytest tests/test_golden_set_mvp.py tests/test_runtime_substrate_baseline.py`
- Result: `PASS`
- Summary: `9` tests passed.

Covered behaviors:

1. The repo manifest preserves the MVP minimum inventory of `UI=20` and `MANGA=20`.
2. Boundary-fixture coverage remains present with `10` fixtures spanning Stage 3 threshold bands and overflow-fit policy.
3. The manifest integrity evaluator reports pass/fail outcomes for label drift, domain balance, freshness, and boundary-fixture completeness.
4. The workspace runtime substrate expected by the repo baseline still exists and stays intact while the golden-set manifest is exported through `packages/config`.

### 2. Dataset integrity validation report

- Command: `python scripts/golden_set_mvp.py`
- Result: `PASS`

Observed report payload:

```json
{
  "manifestVersion": "e8-s1-mvp-2026-03-10",
  "generatedAt": "2026-03-10",
  "summary": {
    "ready": true,
    "requiredDomainCount": 2,
    "minimumPageCount": 40,
    "boundaryFixtureCount": 10
  },
  "inventory": [
    {
      "domain": "UI",
      "requiredPages": 20,
      "actualPages": 20,
      "collectedAt": "2026-02-20",
      "ageDays": 18
    },
    {
      "domain": "MANGA",
      "requiredPages": 20,
      "actualPages": 20,
      "collectedAt": "2026-02-22",
      "ageDays": 16
    }
  ],
  "checks": {
    "labelDrift": {
      "ok": true,
      "violations": []
    },
    "domainBalance": {
      "ok": true,
      "violations": []
    },
    "freshness": {
      "ok": true,
      "violations": [],
      "maxAgeDays": 90
    },
    "boundaryFixtures": {
      "ok": true,
      "violations": [],
      "lowerThresholdFixtures": [
        "ui-stage3-low-01",
        "ui-stage3-low-02",
        "manga-stage3-low-01",
        "manga-stage3-low-02"
      ],
      "upperThresholdFixtures": [
        "ui-stage3-high-01",
        "ui-stage3-high-02",
        "manga-stage3-high-01",
        "manga-stage3-high-02"
      ],
      "overflowFitFixtures": [
        "ui-overflow-fit-01",
        "manga-overflow-fit-01"
      ]
    }
  }
}
```

Assessment:

1. The dataset manifest satisfies the story minimum of `40` pages across the required `UI` and `MANGA` domains.
2. Dataset integrity passes for the acceptance-criterion dimensions called out by `E8-S1`: label drift, domain balance, and freshness.
3. Boundary-fixture coverage includes lower-band, upper-band, and overflow-fit anchors, keeping the semantic baseline reviewable for downstream QA.
4. This repo-local validation is valid evidence for the `E8-S1` QA baseline, but it is not a substitute for RC-scale capacity evidence.

### 3. Source alignment spot-check

- Command: `rg -n "E8-S1|UI 20|MANGA 20|boundary fixtures|G-09|dataset integrity" docs/implement_plan.md docs/08_Testing_QA/Quality_Assurance.md docs/09_Execution_Governance/Performance_and_Capacity_Baseline_8GB.md docs/09_Execution_Governance/RC_Evidence_Pack_Template.md docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md`
- Result: `PASS`

Confirmed source expectations:

1. `docs/implement_plan.md` defines `E8-S1` evidence as dataset manifest plus validation report.
2. `docs/08_Testing_QA/Quality_Assurance.md` sets the MVP minimum at `UI 20`, `MANGA 20`, and at least `10` boundary fixtures.
3. `docs/09_Execution_Governance/Performance_and_Capacity_Baseline_8GB.md` confirms the 40-page minimum is valid for semantic regression only, not for `G-09` capacity sign-off.
4. `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` and `docs/09_Execution_Governance/RC_Evidence_Pack_Template.md` keep release-gate claims tied to explicit evidence and distinguish this repo-local report from full RC artifacts.

## Acceptance Mapping

### Required output: Dataset manifest + validation report

Verified in:

1. `packages/config/src/golden-set-mvp.json`
2. `artifacts/rc/_release_tag_/qa/e8-s1-t3_dataset_validation_report.md`

Confirmed outcomes:

1. The manifest records the MVP minimum inventory and boundary-fixture envelope.
2. The validation report captures the exact pass result for dataset integrity checks.

### Verification: Story-specific verification suite

Verified by focused repo-local evidence:

1. `python -m pytest tests/test_golden_set_mvp.py tests/test_runtime_substrate_baseline.py`
2. `python scripts/golden_set_mvp.py`

### Done evidence: Dataset manifest + validation report

Verified outcomes:

1. The golden-set MVP manifest is present and exportable from the repo config package.
2. Validation evidence records a passing integrity status with the required domain counts and fixture coverage.
3. The task stays bounded to `E8-S1` dataset QA evidence without overstating release-gate completion.

## Evidence Files

1. `packages/config/src/golden-set-mvp.json`
2. `scripts/golden_set_mvp.py`
3. `tests/test_golden_set_mvp.py`
4. `tests/test_runtime_substrate_baseline.py`
5. `docs/09_Execution_Governance/E8-S1-T3_Verification_Evidence.md`
6. `artifacts/rc/_release_tag_/qa/e8-s1-t3_dataset_validation_report.md`

## Residual Limits

1. This task does not execute the full Tier-1 RC suite across the entire release candidate.
2. This task does not satisfy `G-09`; capacity evidence still requires `>= 200` pages across two domains.

# E4-S3-T4 Verification Evidence - Domain Fixtures Report

## Context

- Issue: `TextBridge-urf.5.3.4` (`E4-S3-T4`)
- Story: `E4-S3` - Line clustering + paragraph grouping + reading-order by domain
- Sprint: `S4`
- Gate/Risk: `Mapping quality`

## Scope

This artifact verifies the focused Stage 2 layout helpers and repo-local domain fixtures delivered for `E4-S3`.

Out of scope for this verification artifact:

1. Live OCR/provider execution or full worker runtime orchestration.
2. Full golden-set RC execution outside the focused repo-local Stage 2 slice available in this repo.
3. Validator-report ordering work tracked separately under `E4-S6`.

## Verification Commands

### 1. Stage 2 layout invariant suite

- Command: `python -m unittest discover -s tests -p test_layout_stage2_invariants.py`
- Result: `PASS`
- Summary: `13` tests passed.

Covered behaviors:

1. UI clustering, paragraph grouping, and replay stability stay deterministic for the same normalized input.
2. UI skew handling keeps high-angle lines within the documented relaxed threshold.
3. UI paragraph grouping splits when alignment drifts past the canonical bound.
4. UI and MANGA diverge at the documented line-clustering boundary: UI rejects the fixture at `15px` center delta (`0.375 * h_med`), while MANGA accepts it because `0.375 <= 0.40`.
5. MANGA uses extraction reading order only when `readingOrderConfidence >= 0.70`.
6. MANGA falls back to deterministic heuristic ordering when confidence is below threshold or extraction order ties.
7. Heuristic ordering uses `block_id asc` as the final deterministic tie-break.
8. Input validation rejects boolean impostors for `page`, `readingOrder`, numeric bounding-box fields, and invalid confidence values.

### 2. Domain fixtures harness

- Command: `python -c "<inline layout stage2 harness>"`
- Result: `PASS`

Observed domain fixture payloads:

```json
{
  "manga_boundary": {
    "domain": "MANGA",
    "heightMedian": 40.0,
    "layoutPolicyVersion": "layout-stage2-v1",
    "lines": [
      {
        "blockIds": [
          "block_002",
          "block_001"
        ],
        "bottom": 65.0,
        "engineReadingOrder": null,
        "left": 10.0,
        "lineId": "line-001",
        "page": 0,
        "right": 190.0,
        "top": 10.0
      }
    ],
    "orderedBlockIds": [
      "block_002",
      "block_001"
    ],
    "paragraphs": [
      {
        "blockIds": [
          "block_002",
          "block_001"
        ],
        "lineIds": [
          "line-001"
        ],
        "page": 0,
        "paragraphId": "paragraph-001"
      }
    ],
    "readingOrderConfidence": null,
    "readingOrderSource": "heuristic"
  },
  "manga_extraction_gate": {
    "domain": "MANGA",
    "heightMedian": 40.0,
    "layoutPolicyVersion": "layout-stage2-v1",
    "lines": [
      {
        "blockIds": [
          "block_b",
          "block_a"
        ],
        "bottom": 50.0,
        "engineReadingOrder": 10,
        "left": 20.0,
        "lineId": "line-001",
        "page": 0,
        "right": 380.0,
        "top": 10.0
      }
    ],
    "orderedBlockIds": [
      "block_b",
      "block_a"
    ],
    "paragraphs": [
      {
        "blockIds": [
          "block_b",
          "block_a"
        ],
        "lineIds": [
          "line-001"
        ],
        "page": 0,
        "paragraphId": "paragraph-001"
      }
    ],
    "readingOrderConfidence": 0.7,
    "readingOrderSource": "extraction"
  },
  "manga_fallback_gate": {
    "domain": "MANGA",
    "heightMedian": 40.0,
    "layoutPolicyVersion": "layout-stage2-v1",
    "lines": [
      {
        "blockIds": [
          "block_a",
          "block_b"
        ],
        "bottom": 50.0,
        "engineReadingOrder": 10,
        "left": 20.0,
        "lineId": "line-001",
        "page": 0,
        "right": 380.0,
        "top": 10.0
      }
    ],
    "orderedBlockIds": [
      "block_a",
      "block_b"
    ],
    "paragraphs": [
      {
        "blockIds": [
          "block_a",
          "block_b"
        ],
        "lineIds": [
          "line-001"
        ],
        "page": 0,
        "paragraphId": "paragraph-001"
      }
    ],
    "readingOrderConfidence": 0.69,
    "readingOrderSource": "heuristic"
  },
  "ui_boundary": {
    "domain": "UI",
    "heightMedian": 40.0,
    "layoutPolicyVersion": "layout-stage2-v1",
    "lines": [
      {
        "blockIds": [
          "block_001"
        ],
        "bottom": 50.0,
        "engineReadingOrder": null,
        "left": 10.0,
        "lineId": "line-001",
        "page": 0,
        "right": 90.0,
        "top": 10.0
      },
      {
        "blockIds": [
          "block_002"
        ],
        "bottom": 65.0,
        "engineReadingOrder": null,
        "left": 110.0,
        "lineId": "line-002",
        "page": 0,
        "right": 190.0,
        "top": 25.0
      }
    ],
    "orderedBlockIds": [
      "block_001",
      "block_002"
    ],
    "paragraphs": [
      {
        "blockIds": [
          "block_001"
        ],
        "lineIds": [
          "line-001"
        ],
        "page": 0,
        "paragraphId": "paragraph-001"
      },
      {
        "blockIds": [
          "block_002"
        ],
        "lineIds": [
          "line-002"
        ],
        "page": 0,
        "paragraphId": "paragraph-002"
      }
    ],
    "readingOrderConfidence": null,
    "readingOrderSource": "heuristic"
  }
}
```

Assessment:

1. The boundary fixture proves the documented UI vs MANGA clustering thresholds lead to different but deterministic layout outcomes on the same normalized input.
2. The confidence-gate fixtures prove the MANGA domain switches to extraction order at `0.70` and falls back to heuristic ordering at `0.69`.
3. All observed payloads retain the same `layoutPolicyVersion` and stable ordering fields expected for release-candidate traceability.

### 3. Contract/source alignment spot-check

- Command: `rg -n "E4-S3|0\\.35 \\* h_med|0\\.40 \\* h_med|readingOrderConfidence >= 0\\.70|block_id asc|vertical_overlap_ratio >= 0\\.45" docs/implement_plan.md docs/08_Testing_QA/Quality_Assurance.md docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md docs/09_Execution_Governance/RC_Evidence_Pack_Template.md docs/05_AI_Engines/Four_Stage_Pipeline_V2.md`
- Result: `PASS`

Confirmed source expectations:

1. `docs/implement_plan.md` maps `E4-S3` to the canonical UI/MANGA line-clustering thresholds, `vertical_overlap_ratio >= 0.45`, and deterministic tie-break ordering.
2. `docs/08_Testing_QA/Quality_Assurance.md` requires the MANGA reading-order confidence gate and deterministic ordering expectations relevant to this Stage 2 slice.
3. `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` defines the authoritative Stage 2 rules for line clustering, reading-order selection, and `block_id asc` tie-break semantics.
4. `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` and `docs/09_Execution_Governance/RC_Evidence_Pack_Template.md` confirm this evidence is repo-local prep for release-grade `G-07`/RC reporting, not a substitute for full RC sign-off.

## Acceptance Mapping

### Required output: Domain fixtures report

Verified in `scripts/layout_stage2_invariants.py`, `tests/test_layout_stage2_invariants.py`, and the captured fixture payloads above:

1. UI and MANGA domain fixtures produce deterministic but intentionally different clustering/grouping outcomes at the documented threshold boundary.
2. MANGA reading-order selection respects the `readingOrderConfidence >= 0.70` gate and falls back deterministically below threshold.
3. Stable ordering remains anchored by `block_id asc` when heuristic sort keys tie.

### Verification: Story-specific Stage 2 suite

Verified by focused repo-local evidence:

1. The `layout_stage2` unittest suite passes with `13` targeted tests.
2. The inline harness captures concrete UI and MANGA fixture payloads that match the canonical Stage 2 policy.

### Done evidence: Domain fixtures report

Verified outcomes:

1. `python -m unittest discover -s tests -p test_layout_stage2_invariants.py` passes with `13` tests.
2. The UI boundary fixture resolves to `2` lines / `2` paragraphs, while the same normalized input resolves to `1` line / `1` paragraph in the MANGA domain.
3. MANGA uses extraction order at confidence `0.70` and heuristic order at `0.69`.
4. Heuristic ordering remains deterministic and versioned under `layout-stage2-v1`.

## Evidence Files

1. `scripts/layout_stage2_invariants.py`
2. `tests/test_layout_stage2_invariants.py`
3. `docs/09_Execution_Governance/E4-S3-T4_Verification_Evidence.md`
4. `artifacts/rc/_release_tag_/ai/e4-s3-t4_domain_fixtures_report.md`

## Residual Limits

1. This repo slice does not contain the full RC golden-set or worker runtime needed for release-signoff `G-07`.
2. The available compensating evidence is the focused Stage 2 invariant suite plus repo-local domain fixture payload captures anchored to the canonical docs.

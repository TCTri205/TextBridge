# E4-S3-T4 Domain Fixtures Report

## Summary

- Issue: `TextBridge-urf.5.3.4`
- Story: `E4-S3`
- Verification command: `python -m unittest discover -s tests -p test_layout_stage2_invariants.py`
- Result: `PASS` (`13` tests)
- Layout policy: `layout-stage2-v1`

## Key Outcomes

1. The same normalized boundary fixture yields different deterministic outcomes by domain:
   - `UI`: `2` lines, `2` paragraphs, ordered blocks `["block_001", "block_002"]`
   - `MANGA`: `1` line, `1` paragraph, ordered blocks `["block_002", "block_001"]`
2. The MANGA reading-order gate switches exactly at the documented threshold:
   - `readingOrderConfidence = 0.70` -> `readingOrderSource = "extraction"` with ordered blocks `["block_b", "block_a"]`
   - `readingOrderConfidence = 0.69` -> `readingOrderSource = "heuristic"` with ordered blocks `["block_a", "block_b"]`
3. Focused regression coverage now includes deterministic `block_id asc` tie-break behavior for heuristic ordering.

## Fixture Evidence

```json
{
  "manga_boundary": {
    "orderedBlockIds": [
      "block_002",
      "block_001"
    ],
    "paragraph_count": 1,
    "readingOrderSource": "heuristic",
    "line_count": 1
  },
  "manga_extraction_gate": {
    "orderedBlockIds": [
      "block_b",
      "block_a"
    ],
    "readingOrderConfidence": 0.7,
    "readingOrderSource": "extraction"
  },
  "manga_fallback_gate": {
    "orderedBlockIds": [
      "block_a",
      "block_b"
    ],
    "readingOrderConfidence": 0.69,
    "readingOrderSource": "heuristic"
  },
  "ui_boundary": {
    "orderedBlockIds": [
      "block_001",
      "block_002"
    ],
    "paragraph_count": 2,
    "readingOrderSource": "heuristic",
    "line_count": 2
  }
}
```

## Source Alignment

1. `docs/implement_plan.md` defines the `E4-S3` domain thresholds and deterministic ordering requirements.
2. `docs/08_Testing_QA/Quality_Assurance.md` requires the MANGA confidence gate and deterministic ordering checks.
3. `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` is the authoritative Stage 2 policy source for threshold values and fallback ordering.

## Limits

1. This report is focused repo-local evidence for `E4-S3`, not full RC golden-set execution.
2. Final release-signoff still requires the broader `G-07` evidence pack and human review.

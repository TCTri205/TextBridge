# E5-S1-T3 Verification Evidence - Render Safety Suite

## Context

- Issue: `TextBridge-urf.6.1.3` (`E5-S1-T3`)
- Story: `E5-S1` - Adaptive mask dilation + measurement ring + complexity scoring
- Sprint: `S4`
- Gate/Risk: `Render safety`

## Scope

This artifact verifies the focused Stage 3 render-safety suite delivered for `E5-S1`.

Out of scope for this verification artifact:

1. Live image inpaint execution, seam-score runtime evaluation, or full worker orchestration.
2. Downstream fallback-chain coverage owned by `E5-S2`.
3. Release-candidate golden-set execution outside the repo-local Stage 3 invariant slice available in this repo.

## Verification Commands

### 1. Stage 3 render-safety invariant suite

- Command: `python -m unittest discover -s tests -p test_stage3_inpaint_invariants.py`
- Result: `PASS`
- Summary: `6` tests passed.

Covered behaviors:

1. Adaptive dilation clamps into `[3,8]`, preserves `MORPH_ELLIPSE`, and applies low-confidence plus Manga high-density adjustments.
2. `measurement_ring` is built as `outer_mask - inner_mask` with shared ellipse-kernel geometry and `roi_outer_margin_px = max(d, 6)`.
3. Background complexity metrics normalize into `[0,1]` and emit stable `inpaint-stage3-v1` policy metadata.
4. Threshold-boundary fixtures near `0.35` and `0.65` route to the more conservative fallback branch deterministically.
5. TELEA/NS radius selection stays bucketed by dilation bands instead of runtime heuristics.
6. Invalid dilation or empty measurement-ring inputs fail fast with explicit invariant errors.

### 2. Focused Stage 3 harness

- Command: `python - "<inline stage3 harness>"`
- Result: `PASS`

Observed Stage 3 payloads:

```json
{
  "base_dilation": {
    "dilationPx": 3,
    "domain": "UI",
    "inpaintPolicyVersion": "inpaint-stage3-v1",
    "kernel": "MORPH_ELLIPSE",
    "reasons": [
      "base_area_policy"
    ],
    "roiOuterMarginPx": 6
  },
  "boosted_dilation": {
    "dilationPx": 8,
    "domain": "MANGA",
    "inpaintPolicyVersion": "inpaint-stage3-v1",
    "kernel": "MORPH_ELLIPSE",
    "reasons": [
      "base_area_policy",
      "low_confidence_or_missing_stroke_hint",
      "manga_high_density_bonus"
    ],
    "roiOuterMarginPx": 8
  },
  "complexity": {
    "colorEntropy": 0.5,
    "complexity": 0.6,
    "edgeDensity": 1.0,
    "inpaintPolicyVersion": "inpaint-stage3-v1",
    "localVariance": 0.0,
    "measurementRingPixelCount": 68,
    "thresholdBoundary": false
  },
  "measurement_ring": {
    "dilationPx": 3,
    "innerMaskPixelCount": 29,
    "kernel": "MORPH_ELLIPSE",
    "measurementRingPixelCount": 68,
    "outerMaskPixelCount": 97,
    "roiOuterMarginPx": 6
  },
  "near_high_fallback": {
    "branch": "high",
    "inpaintPolicyVersion": "inpaint-stage3-v1",
    "methods": [
      "INPAINT_NS",
      "SOLID_PATCH"
    ],
    "thresholdBoundary": true
  },
  "near_low_fallback": {
    "branch": "mid",
    "inpaintPolicyVersion": "inpaint-stage3-v1",
    "methods": [
      "INPAINT_TELEA",
      "INPAINT_NS",
      "SOLID_PATCH"
    ],
    "thresholdBoundary": true
  },
  "ns_radius_d6": 3,
  "telea_radius_d3": 2,
  "telea_radius_d8": 4
}
```

Assessment:

1. The helper emits stable Stage 3 policy metadata and deterministic payload shapes suitable for downstream RC evidence.
2. The sampled payloads confirm the required `measurement_ring` geometry and conservative threshold-routing semantics before `E5-S2` expands fallback coverage.
3. Radius bucket outputs match the canonical Stage 3 policy and avoid heuristic drift at boundary dilations.

### 3. Contract/source alignment spot-check

- Command: `rg -n "E5-S1|adaptive dilation|measurement ring|measurement_ring|edge_density|local_variance|color_entropy|MORPH_ELLIPSE|WARN_COMPLEX_BG|ERROR_INPAINT_COMPLEXITY|0\\.35|0\\.65|INPAINT_TELEA|INPAINT_NS|SOLID_PATCH" docs/implement_plan.md docs/08_Testing_QA/Quality_Assurance.md docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md docs/09_Execution_Governance/RC_Evidence_Pack_Template.md docs/05_AI_Engines/Four_Stage_Pipeline_V2.md`
- Result: `PASS`

Confirmed source expectations:

1. `docs/implement_plan.md` defines `E5-S1` as the adaptive dilation and measurement-ring baseline with `Render safety suite` as the evidence target.
2. `docs/08_Testing_QA/Quality_Assurance.md` requires checks for dilation bounds, `MORPH_ELLIPSE`, shared `measurement_ring`, deterministic radius buckets, conservative threshold routing, and render-safety escalation semantics.
3. `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` defines the authoritative Stage 3 dilation formula, `measurement_ring` geometry, complexity score formula, and fallback-threshold behavior.
4. `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` and `docs/09_Execution_Governance/RC_Evidence_Pack_Template.md` confirm this is focused repo-local evidence that prepares, but does not replace, release-grade gate sign-off.

## Acceptance Mapping

### Required output: Render safety suite

Verified in `scripts/stage3_inpaint_invariants.py` and `tests/test_stage3_inpaint_invariants.py`:

1. Adaptive dilation follows the canonical Stage 3 policy and exposes policy-version traceability.
2. `measurement_ring` is shared across complexity metrics and preserves the required ellipse-kernel geometry.
3. Complexity scoring and threshold routing remain deterministic for the repo-local Stage 3 slice.

### Verification: Story-specific verification suite

Verified by focused repo-local evidence:

1. `python -m unittest discover -s tests -p test_stage3_inpaint_invariants.py` passes with `6` targeted tests.
2. The inline harness captures concrete payloads for dilation, ring geometry, complexity scoring, threshold-boundary routing, and radius buckets.

### Done evidence: Render safety suite

Verified outcomes:

1. The Stage 3 render-safety invariant suite passes without failures.
2. The sampled payloads retain `inpaint-stage3-v1` and the expected deterministic data shape.
3. Threshold-boundary fixtures route conservatively at `0.34` and `0.64`, matching the documented `0.35 +/- 0.02` and `0.65 +/- 0.02` policy intent.

## Evidence Files

1. `scripts/stage3_inpaint_invariants.py`
2. `tests/test_stage3_inpaint_invariants.py`
3. `docs/09_Execution_Governance/E5-S1-T3_Verification_Evidence.md`
4. `artifacts/rc/_release_tag_/qa/e5-s1-t3_render_safety_verification.md`

## Residual Limits

1. This repo slice does not contain full image-processing fixtures for seam-score evaluation or release-grade golden-set execution.
2. The available compensating evidence is the focused Stage 3 invariant suite plus payload captures anchored to the canonical docs.

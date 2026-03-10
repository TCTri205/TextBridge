# E4-S6-T2 Verification Evidence - Validator Report Deterministic Ordering

## Context

- Issue: `TextBridge-urf.5.6.2` (`E4-S6-T2`)
- Story: `E4-S6` - Validator report deterministic ordering (`block_id asc`)
- Sprint: `S4`
- Gate/Risk: `Determinism semantics`

## Scope

This artifact verifies the repo-local validator ordering coverage delivered for `E4-S6-T2`.

Out of scope for this verification artifact:

1. Live OCR/provider execution or end-to-end worker orchestration.
2. Full RC golden-set execution outside the focused validator-ordering slice available in this repo.
3. Changes to `block_id` generation, anchor syntax, or unrelated pipeline policy.

## Verification Commands

### 1. Validator ordering invariant suite

- Command: `python -m unittest discover -s tests -p test_canonical_anchor_invariants.py`
- Result: `PASS`
- Summary: `8` tests passed.

Covered behaviors:

1. Canonical markdown generation sorts normalized `TEXT` blocks by `block_id`.
2. Valid one-to-one anchor mappings pass without `missingAnchors`, `duplicateAnchors`, or `orphanAnchors`.
3. `missingAnchors`, `duplicateAnchors`, and `orphanAnchors` are emitted in `block_id asc`.
4. Reordered block input and repeated runs produce the same validator payload for the same markdown fixture.
5. Malformed anchor syntax and invalid normalization inputs still fail with `ERROR_ANCHOR_NORMALIZATION_FAILED`.

### 2. Deterministic validator harness

- Command: `@' ... '@ | python -`
- Result: `PASS`

Observed report payload:

```json
{
  "ok": false,
  "code": "ERROR_MAPPING_FAILED",
  "normalizationPolicyVersion": "anchor-normalization-v1",
  "anchors": [
    {
      "blockId": "block_999",
      "text": "orphan z",
      "rawAnchor": "[orphan z]{#block_999}"
    },
    {
      "blockId": "block_002",
      "text": "two",
      "rawAnchor": "[two]{#block_002}"
    },
    {
      "blockId": "block_010",
      "text": "duplicate second",
      "rawAnchor": "[duplicate second]{#block_010}"
    },
    {
      "blockId": "block_001",
      "text": "orphan a",
      "rawAnchor": "[orphan a]{#block_001}"
    },
    {
      "blockId": "block_010",
      "text": "duplicate first",
      "rawAnchor": "[duplicate first]{#block_010}"
    }
  ],
  "missingAnchors": [
    "block_111"
  ],
  "duplicateAnchors": [
    "block_010"
  ],
  "orphanAnchors": [
    "block_001",
    "block_999"
  ]
}
```

Assessment:

1. Validator output remains stable even when source block order changes.
2. Aggregated defect groups stay sorted by `block_id asc` independent of anchor encounter order.
3. The payload retains `normalizationPolicyVersion`, which provides deterministic audit context for this validator slice.

### 3. Manifest/policy audit linkage spot-check

- Command: `rg -n "layoutPolicyVersion|validator ordering|deterministic manifest|manifest audit|E4-S6" docs/implement_plan.md docs/08_Testing_QA/Quality_Assurance.md docs/09_Execution_Governance/RC_Evidence_Pack_Template.md docs/05_AI_Engines/Four_Stage_Pipeline_V2.md docs/09_Execution_Governance/E4-S2-T3_Verification_Evidence.md`
- Result: `PASS`

Confirmed source expectations:

1. `docs/implement_plan.md` defines `E4-S6` as deterministic validator ordering work with `G-07` evidence.
2. `docs/08_Testing_QA/Quality_Assurance.md` requires deterministic validator report ordering and a deterministic manifest audit for Tier-1 determinism evidence.
3. `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` requires a `layoutPolicyVersion` bump when validator ordering semantics change.
4. `docs/09_Execution_Governance/E4-S2-T3_Verification_Evidence.md` already captures the repo-local manifest audit artifact used as the manifest-side evidence anchor for this story family.

## Acceptance Mapping

### Required output: Validator ordering tests

Verified in `tests/test_canonical_anchor_invariants.py`:

1. Validator defect groups are sorted in `block_id asc`.
2. Missing-anchor evaluation is independent of input block order.
3. Repeated runs preserve the same report payload for the same fixture.

### Verification: Tier-1 determinism suite + manifest audit

Verified by focused repo-local evidence:

1. `python -m unittest discover -s tests -p test_canonical_anchor_invariants.py` passes with `8` tests.
2. The inline validator harness shows stable grouped output for a mixed duplicate/orphan fixture.
3. Manifest-audit linkage is preserved through the existing deterministic manifest evidence in `E4-S2-T3`, which remains the canonical manifest artifact for this repo-local Stage 2 determinism slice.

### Done evidence: Validator ordering tests

Verified outcomes:

1. `missingAnchors`, `duplicateAnchors`, and `orphanAnchors` remain deterministic by `block_id asc`.
2. Reordered `TEXT` block input does not change validator outcome payloads.
3. Existing normalization and malformed-anchor failure semantics remain intact.

## Evidence Files

1. `scripts/canonical_anchor_invariants.py`
2. `tests/test_canonical_anchor_invariants.py`
3. `docs/09_Execution_Governance/E4-S2-T3_Verification_Evidence.md`
4. `docs/09_Execution_Governance/E4-S6-T2_Verification_Evidence.md`

## Residual Limits

1. This repo slice still uses deterministic unit tests and an inline harness rather than a full RC golden-set run.
2. Manifest audit evidence is linked to the existing Stage 2 manifest artifact rather than a new runtime manifest generator in this task.

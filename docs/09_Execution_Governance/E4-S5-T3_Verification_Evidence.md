# E4-S5-T3 Verification Evidence - Canonical Anchor Generation and Text Normalization

## Context

- Issue: `TextBridge-urf.5.5.3` (`E4-S5-T3`)
- Story: `E4-S5` - Canonical anchor generation `[Text]{#block_id}` + text normalization
- Sprint: `S4`
- Gate/Risk: `Mapping integrity`

## Scope

This artifact verifies the repo-local canonical anchor validator suite delivered for `E4-S5`.

Out of scope for this verification artifact:

1. Live OCR/provider execution or end-to-end worker orchestration.
2. Full golden-set RC execution outside the focused repo-local anchor validation slice available in this repo.
3. Story scopes outside `E4-S5`.

## Verification Commands

### 1. Canonical anchor invariant suite

- Command: `python -m unittest discover -s tests -p test_canonical_anchor_invariants.py`
- Result: `PASS`
- Summary: `7` tests passed.

Covered behaviors:

1. Canonical markdown generation emits exactly one `[Text]{#block_id}` anchor per normalized `TEXT` block and sorts output by `block_id`.
2. Valid 1:1 mappings pass without `missingAnchors`, `duplicateAnchors`, or `orphanAnchors`.
3. Duplicate and orphan anchors are reported deterministically by `block_id asc`.
4. Missing anchors are reported deterministically by `block_id asc`.
5. UTF-8 BOM input and zero-width characters are normalized safely within the bounded MVP text envelope.
6. Malformed canonical anchor syntax fails with `ERROR_ANCHOR_NORMALIZATION_FAILED`.
7. Invalid UTF-8 bytes and unsupported control characters fail with `ERROR_ANCHOR_NORMALIZATION_FAILED`.

### 2. Focused validator harness

- Command: `python - "<inline canonical anchor harness>"`
- Result: `PASS`

Observed canonical markdown:

```json
{
  "markdown": "[Cafe planet]{#block_002}\n[Hello world]{#block_010}"
}
```

Observed valid mapping report:

```json
{
  "ok": true,
  "code": null,
  "normalizationPolicyVersion": "anchor-normalization-v1",
  "anchors": [
    {
      "blockId": "block_002",
      "text": "Cafe planet",
      "rawAnchor": "[Cafe planet]{#block_002}"
    },
    {
      "blockId": "block_010",
      "text": "Hello world",
      "rawAnchor": "[Hello world]{#block_010}"
    }
  ],
  "missingAnchors": [],
  "duplicateAnchors": [],
  "orphanAnchors": []
}
```

Observed invalid mapping report:

```json
{
  "ok": false,
  "code": "ERROR_MAPPING_FAILED",
  "normalizationPolicyVersion": "anchor-normalization-v1",
  "anchors": [
    {
      "blockId": "block_010",
      "text": "Hello world",
      "rawAnchor": "[Hello world]{#block_010}"
    },
    {
      "blockId": "block_002",
      "text": "duplicate early",
      "rawAnchor": "[duplicate early]{#block_002}"
    },
    {
      "blockId": "block_002",
      "text": "duplicate late",
      "rawAnchor": "[duplicate late]{#block_002}"
    },
    {
      "blockId": "block_999",
      "text": "orphan z",
      "rawAnchor": "[orphan z]{#block_999}"
    },
    {
      "blockId": "block_111",
      "text": "orphan a",
      "rawAnchor": "[orphan a]{#block_111}"
    }
  ],
  "missingAnchors": [],
  "duplicateAnchors": [
    "block_002"
  ],
  "orphanAnchors": [
    "block_111",
    "block_999"
  ]
}
```

Assessment:

1. Canonical markdown emission is deterministic and bound to normalized `TEXT` blocks only.
2. The validator preserves the required one-to-one mapping semantics and blocks invalid mappings with `ERROR_MAPPING_FAILED`.
3. The emitted report shape contains stable `missing/duplicate/orphan` groupings suitable for downstream render gating and operator diagnostics.

### 3. Contract/source alignment spot-check

- Command: `rg -n "E4-S5|ERROR_MAPPING_FAILED|ERROR_ANCHOR_NORMALIZATION_FAILED|\[Text\]\{#block_id\}|missing anchors|duplicate anchors|orphan anchors" docs/implement_plan.md docs/08_Testing_QA/Quality_Assurance.md docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md docs/09_Execution_Governance/RC_Evidence_Pack_Template.md docs/05_AI_Engines/Four_Stage_Pipeline_V2.md`
- Result: `PASS`

Confirmed source expectations:

1. `docs/implement_plan.md` defines `E4-S5` as canonical anchor generation plus text normalization with anchor validator suite evidence.
2. `docs/08_Testing_QA/Quality_Assurance.md` requires missing, duplicate, and orphan anchor failures to surface as `ERROR_MAPPING_FAILED`, and normalization failures to surface as `ERROR_ANCHOR_NORMALIZATION_FAILED`.
3. `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` defines canonical anchor format `[Text]{#block_id}`, mandatory 1:1 mapping validation, and deterministic validator grouping by `block_id`.

## Acceptance Mapping

### Required output: Anchor validator suite

Verified in `scripts/canonical_anchor_invariants.py` and `tests/test_canonical_anchor_invariants.py`:

1. Canonical anchor generation emits deterministic markdown for normalized `TEXT` blocks.
2. Text normalization enforces bounded UTF-8/Unicode safety and rejects malformed control inputs.
3. Validator reporting remains deterministic across valid, missing, duplicate, and orphan mapping scenarios.

### Verification: Story-specific verification suite

Verified by focused repo-local evidence:

1. `python -m unittest discover -s tests -p test_canonical_anchor_invariants.py` passes with `7` tests.
2. The inline harness captures both valid and invalid report payloads, confirming stable validator semantics beyond assertions alone.

### Done evidence: Anchor validator suite

Verified outcomes:

1. Canonical markdown output is ordered by `block_id` and limited to `TEXT` blocks.
2. Valid mappings produce an `ok=true` report with no mapping defects.
3. Invalid mappings produce `ERROR_MAPPING_FAILED` with deterministic duplicate/orphan ordering.
4. Normalization failures are covered by explicit test cases for malformed syntax, invalid UTF-8, and unsupported control characters.

## Evidence Files

1. `scripts/canonical_anchor_invariants.py`
2. `tests/test_canonical_anchor_invariants.py`
3. `docs/09_Execution_Governance/E4-S5-T3_Verification_Evidence.md`

## Residual Limits

1. This repo slice does not contain the full release-candidate golden-set execution needed for final `G-07` or RC sign-off.
2. The available compensating evidence is the focused canonical anchor suite and inline validator harness anchored to the canonical docs and contracts.

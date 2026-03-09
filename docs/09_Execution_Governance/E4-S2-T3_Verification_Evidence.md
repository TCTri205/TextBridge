# E4-S2-T3 Verification Evidence - Deterministic `block_id` Strategy

## Context

- Issue: `TextBridge-urf.5.2.3` (`E4-S2-T3`)
- Story: `E4-S2` - Deterministic `block_id` strategy
- Sprint: `S4`
- Gate/Risk: `G-07 prep`

## Scope

This artifact verifies the deterministic `block_id` helpers and manifest-audit evidence delivered for `E4-S2`.

Out of scope for this verification artifact:

1. Live OCR/provider execution or end-to-end worker runtime orchestration.
2. Full golden-set RC execution outside the focused repo-local determinism checks available in this slice.
3. Unrelated story scopes outside `E4-S2`.

## Verification Commands

### 1. Deterministic `block_id` invariant suite

- Command: `python -m unittest discover -s tests -p test_block_id_invariants.py`
- Result: `PASS`
- Summary: `6` tests passed.

Covered behaviors:

1. Same normalized input plus same manifest produces identical `block_id` values and canonical ordering.
2. Provider/runtime chunk order does not affect emitted identities or ordered `source_ref` linkage.
3. Bumping `algoVersion` changes emitted `block_id` values as required by the canonical versioning contract.
4. Semantic-equivalent text normalization preserves identity.
5. Ambiguous normalized identity collisions are rejected instead of relying on unstable runtime ordering.
6. Manifest audit coverage confirms all required version/fingerprint fields are present and missing fields are rejected.

### 2. Manifest audit harness

- Command: `python - "<inline manifest audit harness>"`
- Result: `PASS`

Observed manifest payload:

```json
{
  "adapterVersion": "adapter-v1",
  "algoVersion": "block-id-v1",
  "domainProfile": "UI",
  "inpaintPolicyVersion": "inpaint-v1",
  "layoutPolicyVersion": "layout-v2",
  "provider": "external-ocr",
  "providerModelVersion": "ocr-2026-03",
  "providerPayloadVersion": "2026-03-01",
  "renderPolicyVersion": "render-v1",
  "runtimeFingerprint": "linux-x86_64:cpu-8gb:libhash-123"
}
```

Observed deterministic replay snapshot:

```json
{
  "ordered_block_ids": [
    "block-block-id-v1-p0000-0000-0398236bb99e",
    "block-block-id-v1-p0000-0001-c07230b05721",
    "block-block-id-v1-p0001-0002-408ab83edbcb"
  ],
  "source_refs": [
    "chunk-1",
    "chunk-2",
    "chunk-3"
  ],
  "stable_across_reordered_input": true,
  "missing_field_error": "layout_policy_version must be non-empty"
}
```

Assessment:

1. The manifest includes all versioned fields required by the deterministic manifest contract and RC audit template.
2. Reordered provider input still emits the same canonical `block_id` sequence and preserves deterministic source linkage ordering.
3. Missing required manifest fields fail fast instead of allowing a partially specified release-candidate manifest.

### 3. Contract/source alignment spot-check

- Command: `rg -n "E4-S2|determinism_regression_count|manifest audit|block_id ordering|deterministic_manifest|algoVersion|layoutPolicyVersion|inpaintPolicyVersion" docs/implement_plan.md docs/08_Testing_QA/Quality_Assurance.md docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md docs/09_Execution_Governance/RC_Evidence_Pack_Template.md docs/05_AI_Engines/Four_Stage_Pipeline_V2.md`
- Result: `PASS`

Confirmed source expectations:

1. `docs/implement_plan.md` maps `E4-S2` to `G-07` evidence requiring a determinism report plus manifest audit.
2. `docs/08_Testing_QA/Quality_Assurance.md` requires `determinism_regression_count = 0` and a complete `deterministic_manifest` with version/fingerprint fields.
3. `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` defines stable `block_id` behavior, mandatory manifest fields, and version-bump rules for `algoVersion`, `layoutPolicyVersion`, and `inpaintPolicyVersion`.
4. `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` and `docs/09_Execution_Governance/RC_Evidence_Pack_Template.md` confirm `G-07` evidence must include both a determinism report and a manifest audit artifact.

## Acceptance Mapping

### Required output: Deterministic tests

Verified in `scripts/block_id_invariants.py` and `tests/test_block_id_invariants.py`:

1. Deterministic identity generation depends on normalized inputs plus a versioned manifest, not provider runtime order.
2. Canonical ordering is stable across repeated runs and reordered input.
3. Manifest completeness is enforced before identity generation evidence is accepted.

### Verification: Tier-1 determinism suite + manifest audit

Verified by focused repo-local evidence:

1. The deterministic unittest suite passes with `determinism_regression_count = 0` for the focused `block_id` slice in this repo.
2. The inline harness captures the exact manifest payload required for release-candidate traceability and proves stable output across reordered input.

### Done evidence: Deterministic tests

Verified outcomes:

1. `python -m unittest discover -s tests -p test_block_id_invariants.py` passes with `6` tests.
2. Manifest payload includes `provider`, policy versions, `algoVersion`, domain profile, and `runtimeFingerprint`.
3. The focused determinism slice produces identical `block_id` ordering when provider chunk order changes.
4. Missing required manifest fields fail fast with a deterministic validation error.

## Evidence Files

1. `scripts/block_id_invariants.py`
2. `tests/test_block_id_invariants.py`
3. `docs/09_Execution_Governance/E4-S2-T3_Verification_Evidence.md`
4. `artifacts/rc/_release_tag_/ai/e4-s2-t3_determinism_verification.md`

## Residual Limits

1. This repo slice does not contain the full RC golden-set pipeline needed for a release-signoff `G-07` run.
2. The available compensating evidence is the focused deterministic suite plus manifest audit harness anchored to the canonical docs and contracts.

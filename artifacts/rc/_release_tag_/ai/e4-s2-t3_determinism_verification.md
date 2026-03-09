# E4-S2-T3 Determinism Verification Log

- issue_id: `TextBridge-urf.5.2.3`
- story_ref: `E4-S2`
- release_tag: `_release_tag_`
- environment: `local-contract-validation`
- timestamp: `2026-03-09T16:30:16.7144689+07:00`
- operator: `Codex`
- commit_sha: `a2ea379`

## Verification Targets

1. Confirm deterministic `block_id` generation is stable for the same normalized input plus the same manifest.
2. Confirm provider/runtime ordering does not affect canonical `block_id` output.
3. Confirm manifest audit evidence includes all required version/fingerprint fields and rejects incomplete manifests.

## Deterministic Verification Runs

| command | result | notes |
| :-- | :--: | :-- |
| `python -m unittest discover -s tests -p test_block_id_invariants.py` | PASS | `6` tests passed. Covers stable output across repeated runs, runtime-order independence, explicit `algoVersion` bumps, semantic text normalization, collision rejection, and manifest completeness validation. |
| `python - "<inline manifest audit harness>"` | PASS | Emitted a full manifest payload, a stable ordered `block_id` list across reordered input, and a deterministic validation failure when `layout_policy_version` was blank. |
| `rg -n "E4-S2|determinism_regression_count|manifest audit|block_id ordering|deterministic_manifest|algoVersion|layoutPolicyVersion|inpaintPolicyVersion" docs/implement_plan.md docs/08_Testing_QA/Quality_Assurance.md docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md docs/09_Execution_Governance/RC_Evidence_Pack_Template.md docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` | PASS | Story, QA, gate, and RC evidence sources align on `G-07`, deterministic `block_id` behavior, and required manifest fields. |

## Observed Manifest Payload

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

## Observed Deterministic Output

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

- Canonical `block_id` output remained stable when provider input order was reversed.
- The manifest payload is complete for the focused `E4-S2` deterministic slice.
- Incomplete manifest data is rejected before it can contaminate release-candidate evidence.

## Outcome

- verification_status: `PASS`
- done_evidence: `Focused deterministic tests and manifest audit passed for the E4-S2 block_id slice; stable canonical ids were preserved across reordered input and incomplete manifests were rejected.`
- unblock_statement: `E4-S2 verification/evidence is ready for story closure review.`

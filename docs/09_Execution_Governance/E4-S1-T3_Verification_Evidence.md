# E4-S1-T3 Verification Evidence - Provider Adapter Normalization

## Context

- Issue: `TextBridge-urf.5.1.3` (`E4-S1-T3`)
- Story: `E4-S1` - Provider adapter normalization + canonical validation errors
- Sprint: `S3`
- Gate/Risk: `Adapter fidelity`

## Scope

This artifact verifies the provider-adapter normalization helpers and focused deterministic tests delivered for `E4-S1`.

Out of scope for this verification artifact:

1. Live provider integration or worker runtime execution.
2. API governance index updates.
3. Performance benchmarking beyond the deterministic CPU 8GB normalization envelope checks in repo-local helpers.

## Verification Commands

### 1. Provider adapter invariant suite

- Command: `python -m unittest discover -s tests -p test_provider_adapter_invariants.py`
- Result: `PASS`
- Summary: `7` tests passed.

Covered behaviors:

1. Invalid payloads map to `ERROR_PROVIDER_PAYLOAD_INVALID` with stable `400` semantics.
2. Invalid grounding boxes map to `ERROR_PROVIDER_GROUNDING_INVALID`.
3. Missing or zero page dimensions map to `ERROR_PROVIDER_PAGE_DIMENSIONS_MISSING` with `422` semantics.
4. Orientation correction and format normalization are applied before chunk pixel-box projection.
5. Oversized pages fail fast with `ERROR_ADAPTER_NORMALIZATION_FAILED` when the 8GB profile envelope cannot be met safely.
6. Repeated normalization runs over identical payloads produce identical outputs.
7. Unsupported image formats are rejected by the whitelist.

### 2. Deterministic normalization harness

- Command: `python - "<inline provider adapter harness>"`
- Result: `PASS`

Observed normalized payload:

```python
{'provider': 'external-ocr', 'providerPayloadVersion': '2026-01-01', 'runtimeProfile': 'cpu-8gb', 'pages': [{'page': 0, 'imageFormat': 'JPEG', 'sourceWidth': 3200, 'sourceHeight': 6000, 'sourceRotationDegrees': 90, 'correctedWidth': 6000, 'correctedHeight': 3200, 'normalizedWidth': 4096, 'normalizedHeight': 2184, 'downsampleScale': 0.682667}, {'page': 1, 'imageFormat': 'PNG', 'sourceWidth': 1800, 'sourceHeight': 2400, 'sourceRotationDegrees': 0, 'correctedWidth': 1800, 'correctedHeight': 2400, 'normalizedWidth': 1800, 'normalizedHeight': 2400, 'downsampleScale': 1.0}], 'chunks': [{'providerChunkId': 'chunk-1', 'page': 0, 'normalizedBox': {'left': 0.1, 'top': 0.2, 'right': 0.4, 'bottom': 0.5}, 'pixelBox': {'x': 409, 'y': 436, 'w': 1230, 'h': 656}, 'text': 'Hello world'}, {'providerChunkId': 'chunk-2', 'page': 1, 'normalizedBox': {'left': 0.1, 'top': 0.1, 'right': 0.4, 'bottom': 0.3}, 'pixelBox': {'x': 180, 'y': 240, 'w': 540, 'h': 480}, 'text': 'Second page'}]}
```

Observed canonical error mappings:

```python
{'invalid_payload_error': 'ERROR_PROVIDER_PAYLOAD_INVALID', 'status_code': 400, 'retryable': False}
{'missing_dimensions_error': 'ERROR_PROVIDER_PAGE_DIMENSIONS_MISSING', 'status_code': 422, 'retryable': False}
{'oversize_error': 'ERROR_ADAPTER_NORMALIZATION_FAILED', 'status_code': 500, 'retryable': True}
```

Observed deterministic replay check:

```python
{'deterministic_equal': True, 'normalized_page': {'page': 0, 'imageFormat': 'JPEG', 'sourceWidth': 3200, 'sourceHeight': 6000, 'sourceRotationDegrees': 90, 'correctedWidth': 6000, 'correctedHeight': 3200, 'normalizedWidth': 4096, 'normalizedHeight': 2184, 'downsampleScale': 0.682667}, 'pixel_box': {'x': 409, 'y': 436, 'w': 1230, 'h': 656}}
```

Assessment:

1. Rotation `90` is corrected before sizing, producing a `6000x3200` corrected page and a bounded `4096x2184` normalized page on the `cpu-8gb` profile.
2. Format whitelist normalization canonicalizes `jpeg` to `JPEG` and preserves `png` as `PNG`.
3. Safe resize/downsample stays deterministic across repeated runs and yields stable chunk pixel boxes.
4. Invalid payload and missing-dimension cases map to the contract-defined error codes and status classes.

### 3. Contract/source alignment spot-check

- Command: `rg -n "E4-S1|ERROR_PROVIDER_PAYLOAD_INVALID|ERROR_PROVIDER_PAGE_DIMENSIONS_MISSING|ERROR_ADAPTER_NORMALIZATION_FAILED|orientation|downsample|8GB" docs/implement_plan.md docs/08_Testing_QA/Quality_Assurance.md docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md docs/09_Execution_Governance/RC_Evidence_Pack_Template.md docs/05_AI_Engines/Four_Stage_Pipeline_V2.md`
- Result: `PASS`

Confirmed source expectations:

1. `docs/implement_plan.md` locks `E4-S1` to canonical error mapping plus deterministic orientation/resize handling on the 8GB profile.
2. `docs/08_Testing_QA/Quality_Assurance.md` lists `ERROR_PROVIDER_PAYLOAD_INVALID` and `ERROR_PROVIDER_PAGE_DIMENSIONS_MISSING` as explicit QA expectations.
3. `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` anchors the CPU 8GB baseline and canonical error set used by the helper/tests.

## Acceptance Mapping

### Required output: Provider adapter normalization + canonical validation errors

Verified in `scripts/provider_adapter_invariants.py` and `tests/test_provider_adapter_invariants.py`:

1. Provider payload validation raises stable canonical errors for malformed payloads, missing page dimensions, invalid grounding, duplicates, and unsupported formats.
2. Orientation correction, format whitelist normalization, and deterministic resize/downsample are applied before output emission.
3. Oversized inputs that cannot be normalized inside the `cpu-8gb` envelope fail fast with `ERROR_ADAPTER_NORMALIZATION_FAILED`.

### Verification: Adapter suite + deterministic normalization tests

Verified by deterministic repo-local evidence:

1. The focused unittest suite passes for canonical negative paths, normalization behavior, and deterministic replay.
2. The inline harness captures concrete normalized output, exact pixel-box projection, and canonical error/status mapping.

### Done evidence: Invalid payload/page dimensions map dung error codes; normalization orientation/format whitelist + safe resize/downsample

Verified contract outcomes:

1. Invalid provider payloads return `ERROR_PROVIDER_PAYLOAD_INVALID` with `400`.
2. Missing page dimensions return `ERROR_PROVIDER_PAGE_DIMENSIONS_MISSING` with `422`.
3. Orientation correction plus whitelist normalization produce stable `JPEG`/`PNG` outputs before chunk projection.
4. Safe resize/downsample on the 8GB baseline yields deterministic `4096x2184` normalization for the oversized rotated page in the fixture.
5. Envelope-breaking inputs fail fast with `ERROR_ADAPTER_NORMALIZATION_FAILED`.

## Evidence Files

1. `scripts/provider_adapter_invariants.py`
2. `tests/test_provider_adapter_invariants.py`
3. `docs/09_Execution_Governance/E4-S1-T3_Verification_Evidence.md`
4. `artifacts/rc/_release_tag_/qa/e4-s1-t3_provider_adapter_verification.md`

## Residual Limits

1. No live provider payload or runtime worker pipeline is wired in this repo slice.
2. For this task scope, focused deterministic tests plus the inline normalization harness are the available compensating proof for adapter fidelity.

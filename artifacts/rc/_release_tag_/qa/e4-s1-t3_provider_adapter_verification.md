# E4-S1-T3 Provider Adapter Verification Log

- issue_id: `TextBridge-urf.5.1.3`
- story_ref: `E4-S1`
- release_tag: `_release_tag_`
- environment: `local-contract-validation`
- timestamp: `2026-03-09T15:00:07.7776881+07:00`
- operator: `Codex`
- commit_sha: `ed3175c`

## Verification Targets

1. Confirm invalid provider payload and missing page dimensions map to canonical error codes.
2. Confirm orientation correction, format whitelist enforcement, and safe resize/downsample behave deterministically on the `cpu-8gb` profile.
3. Confirm oversize inputs outside the safe envelope fail fast with the canonical adapter-normalization failure.

## Deterministic Verification Runs

| command | result | notes |
| :-- | :--: | :-- |
| `python -m unittest discover -s tests -p test_provider_adapter_invariants.py` | PASS | `7` tests passed. Covers canonical payload/grounding/page-dimension failures, whitelist rejection, safe resize/downsample, fail-fast oversize handling, and deterministic replay. |
| `python - "<inline provider adapter harness>"` | PASS | Produced a normalized `cpu-8gb` payload with `90` degree orientation correction, `JPEG`/`PNG` whitelist normalization, stable pixel-box projection, and canonical error snapshots for invalid payload, missing dimensions, and oversize inputs. |
| `rg -n "E4-S1|ERROR_PROVIDER_PAYLOAD_INVALID|ERROR_PROVIDER_PAGE_DIMENSIONS_MISSING|ERROR_ADAPTER_NORMALIZATION_FAILED|orientation|downsample|8GB" docs/implement_plan.md docs/08_Testing_QA/Quality_Assurance.md docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md docs/09_Execution_Governance/RC_Evidence_Pack_Template.md docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` | PASS | Story, QA, and stage-contract sources align with the verified canonical errors and 8GB normalization envelope. |

## Observed Normalization Output

```python
{'provider': 'external-ocr', 'providerPayloadVersion': '2026-01-01', 'runtimeProfile': 'cpu-8gb', 'pages': [{'page': 0, 'imageFormat': 'JPEG', 'sourceWidth': 3200, 'sourceHeight': 6000, 'sourceRotationDegrees': 90, 'correctedWidth': 6000, 'correctedHeight': 3200, 'normalizedWidth': 4096, 'normalizedHeight': 2184, 'downsampleScale': 0.682667}, {'page': 1, 'imageFormat': 'PNG', 'sourceWidth': 1800, 'sourceHeight': 2400, 'sourceRotationDegrees': 0, 'correctedWidth': 1800, 'correctedHeight': 2400, 'normalizedWidth': 1800, 'normalizedHeight': 2400, 'downsampleScale': 1.0}], 'chunks': [{'providerChunkId': 'chunk-1', 'page': 0, 'normalizedBox': {'left': 0.1, 'top': 0.2, 'right': 0.4, 'bottom': 0.5}, 'pixelBox': {'x': 409, 'y': 436, 'w': 1230, 'h': 656}, 'text': 'Hello world'}, {'providerChunkId': 'chunk-2', 'page': 1, 'normalizedBox': {'left': 0.1, 'top': 0.1, 'right': 0.4, 'bottom': 0.3}, 'pixelBox': {'x': 180, 'y': 240, 'w': 540, 'h': 480}, 'text': 'Second page'}]}
```

Assessment:

- Rotation correction happens before size enforcement.
- The oversized rotated page is normalized into the 8GB-safe envelope at `4096x2184`.
- Chunk ordering and pixel-box projection remain deterministic.

## Observed Canonical Errors

```python
{'invalid_payload_error': 'ERROR_PROVIDER_PAYLOAD_INVALID', 'status_code': 400, 'retryable': False}
{'missing_dimensions_error': 'ERROR_PROVIDER_PAGE_DIMENSIONS_MISSING', 'status_code': 422, 'retryable': False}
{'oversize_error': 'ERROR_ADAPTER_NORMALIZATION_FAILED', 'status_code': 500, 'retryable': True}
```

## Determinism Check

```python
{'deterministic_equal': True, 'normalized_page': {'page': 0, 'imageFormat': 'JPEG', 'sourceWidth': 3200, 'sourceHeight': 6000, 'sourceRotationDegrees': 90, 'correctedWidth': 6000, 'correctedHeight': 3200, 'normalizedWidth': 4096, 'normalizedHeight': 2184, 'downsampleScale': 0.682667}, 'pixel_box': {'x': 409, 'y': 436, 'w': 1230, 'h': 656}}
```

## Outcome

- verification_status: `PASS`
- done_evidence: `Invalid payload and page-dimension failures map to canonical errors; orientation correction, whitelist normalization, and safe resize/downsample remain deterministic on the cpu-8gb baseline.`
- unblock_statement: `E4-S1 verification/evidence is ready for story closure review.`

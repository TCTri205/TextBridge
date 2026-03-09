# JSON Schema Test Recipe V2.1

---

## Purpose

Provide a repeatable validation recipe for TextBridge V2.1 JSON Schemas so BE/FE/QA can detect contract drift early.

## Scope

- Validate sample payloads against schema bundle in `docs/04_API_Contracts/jsonschema/`
- Cover both public contract payloads and operational audit-event fixtures tied to release evidence
- Run locally and in CI
- Cover both pass and fail cases

---

## 1. Prerequisites

1. Python 3.10+
2. `jsonschema` package:

```bash
python -m pip install jsonschema
```

---

## 2. Directory Layout

- Schemas: `docs/04_API_Contracts/jsonschema/`
- Examples: `docs/04_API_Contracts/jsonschema/examples/`
- Validator script: `scripts/validate_jsonschemas.py`

---

## 3. Local Run

```bash
python scripts/validate_jsonschemas.py
```

Expected behavior:

- exits with code `0` when all tests pass
- exits with non-zero code when any case fails

---

## 4. CI Run (Generic)

```bash
python -m pip install jsonschema
python scripts/validate_jsonschemas.py
```

Recommended policy:

- Contract-impact PR must fail CI if schema tests fail.

---

## 5. Current Test Matrix

1. `patch-layout-request.v2.schema.json`
   - valid: `valid_patch_layout.json`
   - invalid: `invalid_patch_layout_missing_base.json`
2. `render-request.v2.schema.json`
   - valid: `valid_render_request.json`
   - invalid: `invalid_render_request_missing_domain.json`
3. `upload-url-response.v2.schema.json`
   - valid: `valid_upload_url_response.json`
   - invalid: `invalid_upload_url_response_missing_headers.json`
4. `block.v2.schema.json`
   - valid: `valid_block.json`
   - invalid: `invalid_block_unknown_type.json`
5. `layout-document.v2.schema.json`
   - valid: `valid_layout_document.json`
   - invalid: `invalid_layout_document_bad_status.json`
6. `render-job.v2.schema.json`
   - valid: `valid_render_job.json`
   - invalid: `invalid_render_job_progress_over_100.json`
7. `document-list-data.v2.schema.json`
   - valid: `valid_document_list_data.json`
   - invalid: `invalid_document_list_data_bad_status.json`
8. `document-history.v2.schema.json`
   - valid: `valid_document_history.json`
   - invalid: `invalid_document_history_bad_snapshot_status.json`
9. `blocks-data.v2.schema.json`
   - valid: `valid_blocks_data.json`
   - invalid: `invalid_blocks_data_missing_block_id.json`
10. `error-response.v2.schema.json`
   - valid: `valid_error_snapshot_conflict.json`
   - invalid: `invalid_error_unknown_code.json`
11. `api-audit-log-event.v2.schema.json`
   - valid: `valid_api_audit_log_event_allow.json`
   - valid: `valid_api_audit_log_event_reject.json`
   - invalid: `invalid_api_audit_log_event_missing_result_code.json`

---

## 6. Drift Response Rule

When a test fails:

1. Confirm if change is intentional.
2. Update all impacted artifacts in lockstep:
   - `openapi.v2.1.full.yaml`
   - `jsonschema/*.json`
   - `Frontend_Interface_Contracts_V21.md`
   - `Enums_and_Error_Registry.md` (if enum/error/warning changed)
   - Operational audit fixtures/evidence if request-trace fields changed
3. Add/update pass+fail examples for new behavior.

---

## 7. Ownership

- API owner: updates schemas and OpenAPI
- FE owner: updates TS interfaces and parsing expectations
- QA owner: ensures recipe is run in CI and evidence is attached to PR

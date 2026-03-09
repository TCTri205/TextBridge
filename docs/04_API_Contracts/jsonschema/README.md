# TextBridge V2.1 JSON Schemas

Machine-readable JSON Schema bundle for `/v2/` public contracts and adjacent audit evidence contracts.

## Files

- `common.v2.schema.json`: canonical enums and shared object definitions.
- `block.v2.schema.json`
- `layout-document.v2.schema.json`
- `render-job.v2.schema.json`
- `error-response.v2.schema.json`
- `patch-layout-request.v2.schema.json`
- `render-request.v2.schema.json`
- `upload-url-request.v2.schema.json`
- `upload-url-response.v2.schema.json`
- `document-list-data.v2.schema.json`
- `document-history.v2.schema.json`
- `blocks-data.v2.schema.json`
- `api-audit-log-event.v2.schema.json`: internal audit event schema for release-critical `/v2` request traces.

## Notes

- Draft: JSON Schema 2020-12.
- API payload casing is `camelCase`.
- Internal audit event fixtures may use `snake_case` when they model operational telemetry rather than public payloads.
- `ERROR_*` and `WARN_*` values are locked to canonical registry.
- For full endpoint mapping and envelopes, see `../openapi.v2.1.full.yaml`.

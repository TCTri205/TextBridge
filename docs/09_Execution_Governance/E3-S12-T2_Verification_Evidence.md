# E3-S12-T2 Verification Evidence - API Audit Logging Schema

## Context

- Issue: `TextBridge-urf.4.12.2` (`E3-S12-T2`)
- Story: `E3-S12` - API audit logging schema (`request_id`, `actor_id`, `workspace_id`, `endpoint`, `result_code`)
- Sprint: `S3`
- Gate/Risk: `Auditability`

## Scope

This artifact verifies the audit-log schema and sample events added for release-critical `/v2` request traces.

Out of scope for this verification artifact:

1. Live API middleware, sinks, or database persistence for audit records.
2. Non-API telemetry outside release-critical request boundaries.
3. OpenAPI endpoint behavior changes unrelated to the request-trace field contract.

## Verification Commands

### 1. Parse audit invariant suite

- Command: `python -m unittest discover -s tests -p test_parse_document_invariants.py`
- Result: `PASS`
- Summary: `16` tests passed.
- Evidence focus: allow/reject audit samples include `result_code` together with `request_id`, `actor_id`, `workspace_id`, and `endpoint`.

### 2. Render audit invariant suite

- Command: `python -m unittest discover -s tests -p test_render_job_invariants.py`
- Result: `PASS`
- Summary: `13` tests passed.
- Evidence focus: render audit samples preserve the required trace tuple for accepted and rejected requests.

### 3. Audit schema validation

- Command: `python scripts/validate_jsonschemas.py`
- Result: `PASS`
- Evidence focus:
  1. `valid_api_audit_log_event_allow.json` passes.
  2. `valid_api_audit_log_event_reject.json` passes.
  3. `invalid_api_audit_log_event_missing_result_code.json` is rejected.

### 4. Deterministic sample harness

- Command: inline Python harness invoking `evaluate_parse_guardrail(...)` and `evaluate_render_guardrail(...)`
- Result: `PASS`

Observed allow sample:

```python
{
    'request_id': 'req-parse-e3-s12',
    'actor_id': 'actor-e3-s12',
    'workspace_id': 'ws-e3-s12',
    'endpoint': '/v2/documents/parse',
    'result_code': 202,
    'decision': 'allow',
    'reason': 'guard_pass',
    'error_code': None,
    'retry_after_seconds': None
}
```

Observed reject sample:

```python
{
    'request_id': 'req-render-e3-s12',
    'actor_id': 'actor-e3-s12',
    'workspace_id': 'ws-e3-s12',
    'endpoint': '/v2/render',
    'result_code': 429,
    'decision': 'reject',
    'reason': 'quota_exceeded',
    'error_code': 'ERROR_QUOTA_EXCEEDED',
    'retry_after_seconds': None
}
```

## Acceptance Mapping

### Required output: API audit log schema + sample events

Verified by:

1. `docs/04_API_Contracts/jsonschema/api-audit-log-event.v2.schema.json`
2. Sample fixtures under `docs/04_API_Contracts/jsonschema/examples/`
3. Guardrail audit events emitted by the parse/render invariant harnesses

### Verification: Audit log schema tests + sample validation

Verified by:

1. Focused parse/render invariant suites that inspect emitted audit events.
2. JSON Schema validation of valid and invalid audit-event fixtures.
3. Deterministic sample harness covering one allow path and one reject path.

### Done evidence: Every release-critical request has trace fields

Verified outcomes:

1. Accepted request samples carry `request_id`, `actor_id`, `workspace_id`, `endpoint`, and `result_code=202`.
2. Rejected request samples carry the same trace tuple plus reject-specific fields such as `error_code`.
3. Missing `result_code` is rejected by schema validation.

## Evidence Files

1. `scripts/parse_document_invariants.py`
2. `scripts/render_job_invariants.py`
3. `tests/test_parse_document_invariants.py`
4. `tests/test_render_job_invariants.py`
5. `scripts/validate_jsonschemas.py`
6. `docs/04_API_Contracts/Schemas.md`
7. `docs/04_API_Contracts/jsonschema/README.md`
8. `docs/04_API_Contracts/jsonschema/api-audit-log-event.v2.schema.json`
9. `docs/04_API_Contracts/jsonschema/examples/valid_api_audit_log_event_allow.json`
10. `docs/04_API_Contracts/jsonschema/examples/valid_api_audit_log_event_reject.json`
11. `docs/04_API_Contracts/jsonschema/examples/invalid_api_audit_log_event_missing_result_code.json`
12. `docs/09_Execution_Governance/E3-S12-T2_Verification_Evidence.md`

## Residual Limits

1. The repository still models audit emission through deterministic harnesses rather than a live HTTP server.
2. This task locks the audit event contract and examples, but not downstream storage/indexing implementation.

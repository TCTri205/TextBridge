# E3-S10-T2 Verification Evidence - Parse/Render Guardrails

## Context

- Issue: `TextBridge-urf.4.10.2` (`E3-S10-T2`)
- Story: `E3-S10` - Rate-limit/quota guard parse/render
- Sprint: `S5`
- Gate/Risk: `Operational guardrail`

## Scope

This artifact verifies the rate-limit/quota guard behavior added to the parse/render endpoint harnesses for `E3-S10`.

Out of scope for this verification artifact:

1. Live API gateway, WAF, or distributed rate-limit infrastructure.
2. Real queue admission, persistent quota counters, or staging environment rollout.
3. Unrelated governance checklist changes.

## Verification Commands

### 1. Parse guard invariant suite

- Command: `python -m unittest discover -s tests -p test_parse_document_invariants.py`
- Result: `PASS`
- Summary: `10` tests passed.

Covered behaviors:

1. Parse success path still transitions `UPLOADED -> PARSING`.
2. Public accepted envelope remains provider-safe.
3. Rate-limit reject path returns HTTP `429` with `ERROR_RATE_LIMIT_EXCEEDED`.
4. Quota reject path returns HTTP `429` with `ERROR_QUOTA_EXCEEDED`.
5. Guard rejects do not mutate document state or dispatch parse work.
6. Reject path records audit context for traceability.

### 2. Render guard invariant suite

- Command: `python -m unittest discover -s tests -p test_render_job_invariants.py`
- Result: `PASS`
- Summary: `13` tests passed.

Covered behaviors:

1. Existing idempotency and single-active-job invariants remain intact.
2. Rate-limit reject path returns HTTP `429` with `ERROR_RATE_LIMIT_EXCEEDED`.
3. Quota reject path returns HTTP `429` with `ERROR_QUOTA_EXCEEDED`.
4. Guard rejects do not create render jobs.
5. Reject path records audit context for traceability.

### 3. Deterministic reject-path harness

- Command: `python - < inline harness for parse/render guard rejects >`
- Result: `PASS`

Observed parse reject decision:

```python
{'parse_decision': {'action': 'reject', 'status_code': 429, 'reason': 'rate_limit_exceeded', 'error_code': 'ERROR_RATE_LIMIT_EXCEEDED'}}
```

Observed parse audit event:

```python
{'parse_audit': {'request_id': 'req-parse-e3-s10', 'workspace_id': 'ws-e3-s10', 'actor_id': 'actor-e3-s10', 'endpoint': '/v2/documents/parse', 'decision': 'reject', 'reason': 'rate_limit_exceeded', 'error_code': 'ERROR_RATE_LIMIT_EXCEEDED', 'retry_after_seconds': 30, 'timestamp': '2026-03-09T05:25:25.978728+00:00'}}
```

Observed render reject decision:

```python
{'render_decision': {'action': 'reject', 'status_code': 429, 'reason': 'quota_exceeded', 'error_code': 'ERROR_QUOTA_EXCEEDED'}}
```

Observed render public error envelope:

```python
{'render_envelope': {'error': {'code': 'ERROR_QUOTA_EXCEEDED', 'message': 'Workspace quota exceeded for this endpoint', 'details': {'requestId': 'req-render-e3-s10'}}}}
```

Observed render audit event:

```python
{'render_audit': {'request_id': 'req-render-e3-s10', 'workspace_id': 'ws-e3-s10', 'actor_id': 'actor-e3-s10', 'endpoint': '/v2/render', 'decision': 'reject', 'reason': 'quota_exceeded', 'error_code': 'ERROR_QUOTA_EXCEEDED', 'retry_after_seconds': None, 'timestamp': '2026-03-09T05:25:25.978728+00:00'}}
```

Assessment:

1. Both endpoints fail fast with canonical `429` responses before parse/render work admission.
2. Public error payloads remain limited to canonical code/message/details.
3. Reject paths preserve audit context by request/workspace/actor/endpoint/decision.

### 4. Contract/source alignment spot-check

- Command: `rg -n "ERROR_RATE_LIMIT_EXCEEDED|ERROR_QUOTA_EXCEEDED|'429'|retryAfterSeconds" docs/04_API_Contracts/openapi.v2.1.full.yaml docs/04_API_Contracts/Schemas.md docs/04_API_Contracts/Enums_and_Error_Registry.md docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md docs/04_API_Contracts/jsonschema/common.v2.schema.json`
- Result: `PASS`

Confirmed source expectations:

1. `docs/04_API_Contracts/openapi.v2.1.full.yaml` declares `429` for both `POST /v2/documents/parse` and `POST /v2/render`.
2. `docs/04_API_Contracts/Schemas.md` documents the two new canonical error envelopes and auditability requirement.
3. `docs/04_API_Contracts/Enums_and_Error_Registry.md` registers `ERROR_RATE_LIMIT_EXCEEDED` and `ERROR_QUOTA_EXCEEDED`.
4. `docs/04_API_Contracts/jsonschema/common.v2.schema.json` and `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md` stay aligned on the expanded `ErrorCodeV2` union.

## Acceptance Mapping

### Required output: Rate-limit/quota guard for parse/render + canonical errors

Verified in `scripts/parse_document_invariants.py`, `scripts/render_job_invariants.py`, and the focused test suites:

1. Parse/render entrypoints reject when rate-limit or quota has been exhausted.
2. Rejects use canonical public errors `ERROR_RATE_LIMIT_EXCEEDED` and `ERROR_QUOTA_EXCEEDED`.
3. Existing parse success and render idempotency/single-active-job behaviors remain covered.

### Verification: Resilience tests + quota exceed tests

Verified by deterministic repo-local evidence:

1. Parse invariant suite passes with new guard reject-path cases.
2. Render invariant suite passes with new guard reject-path cases.
3. Inline harness proves reject decisions carry audit context and public-safe error envelopes.

### Done evidence: Vuot quota tra canonical error co auditability

Verified outcomes:

1. Quota exceed returns HTTP `429` with `ERROR_QUOTA_EXCEEDED`.
2. Rate-limit exceed returns HTTP `429` with `ERROR_RATE_LIMIT_EXCEEDED`.
3. Reject paths remain auditable by `request_id`, `workspace_id`, `actor_id`, `endpoint`, and `decision`.
4. Public error payloads avoid internal rule-state leakage.

## Evidence Files

1. `scripts/parse_document_invariants.py`
2. `scripts/render_job_invariants.py`
3. `tests/test_parse_document_invariants.py`
4. `tests/test_render_job_invariants.py`
5. `docs/04_API_Contracts/openapi.v2.1.full.yaml`
6. `docs/04_API_Contracts/Schemas.md`
7. `docs/04_API_Contracts/Enums_and_Error_Registry.md`
8. `docs/04_API_Contracts/jsonschema/common.v2.schema.json`
9. `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md`
10. `docs/09_Execution_Governance/E3-S10-T2_Verification_Evidence.md`

## Residual Limits

1. This repo slice uses deterministic harnesses instead of a live HTTP server or distributed limiter.
2. Quota counters and rate windows are modeled as explicit preconditions in the harness, not backed by persistent runtime storage.
